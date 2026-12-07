"""Router task edits reuse Agent claims, never the staff ownership override."""

# ruff: noqa: F811

import pytest
from django.test import Client

from coordinator import services
from coordinator.models import (
    Agent,
    PlanningCard,
    PlanningJob,
    ProjectPlan,
    Task,
    VoiceToolResult,
    WorkerSession,
)
from tests.test_voice import call, chat, completion, owner, tool_call, voice  # noqa: F401

pytestmark = pytest.mark.django_db


def snapshot(task):
    task.refresh_from_db()
    return (
        dict(Task.objects.values().get(pk=task.pk)),
        list(task.events.values()),
        list(VoiceToolResult.objects.values()),
        list(PlanningJob.objects.values()),
    )


@pytest.mark.parametrize(
    "operation,payload",
    [
        ("update_task", {"title": "Renamed", "description": "", "priority": 0}),
        ("add_task_note", {"message": "Owner requested a note"}),
        ("update_task_status", {"status": "blocked", "reason": "Waiting for design"}),
        ("update_task_status", {"status": "review", "result_summary": "User requested review"}),
        ("update_task_status", {"status": "done", "result_summary": "User confirmed"}),
        ("update_task_status", {"status": "cancelled"}),
    ],
)
@pytest.mark.parametrize("claimed", [False, True])
def test_unstarted_and_acting_owner_mutations_are_real_and_audited(
    voice, project, owner, operation, payload, claimed
):
    _, grant = voice
    task = Task.objects.create(project=project, title="Original", description="Before")
    agent = Agent.objects.get(name="pm-router")
    if claimed:
        services.claim_task(agent, task.pk)
    result = call(grant, operation, {"id": task.pk, **payload})
    assert result.status_code == 200, result.content
    task.refresh_from_db()
    body = result.json()["result"]
    assert (body["id"], body["title"], body["status"]) == (task.pk, task.title, task.status)
    event = task.events.first()
    assert event.agent == agent and event.actor_user == owner
    if operation == "update_task":
        assert (task.title, task.description, task.priority) == ("Renamed", "", 0)
    elif operation == "add_task_note":
        assert "Owner requested a note" in event.message
    else:
        assert task.status == payload["status"]
    # The same read model as the dashboard observes the committed mutation.
    assert call(grant, "get_task", {"id": task.pk}).json()["result"]["status"] == task.status


@pytest.mark.parametrize(
    "operation,payload",
    [
        ("update_task", {"title": "Forbidden", "priority": 1}),
        ("update_task_status", {"status": "done", "result_summary": "Not ours"}),
        ("add_task_note", {"message": "Forbidden"}),
        ("claim_task", {}),
    ],
)
@pytest.mark.parametrize("reserved", ["claim", "queued", "running"])
def test_foreign_owner_or_job_reservation_refused_without_partial_mutation(
    voice, project, operation, payload, reserved
):
    _, grant = voice
    foreign = Agent.objects.create(name="foreign-worker")
    task = Task.objects.create(project=project, title="Foreign work")
    if reserved == "claim":
        services.claim_task(foreign, task.pk)
    else:
        worker = services.provision_worker("foreign-machine", foreign)
        plan = ProjectPlan.objects.create(project=project)
        card = PlanningCard.objects.create(plan=plan, task=task, title=task.title)
        PlanningJob.objects.create(plan=plan, card=card, worker=worker, status=reserved)
    before = snapshot(task)
    result = call(grant, operation, {"id": task.pk, **payload})
    assert result.status_code == 403, result.content
    message = result.json()["detail"]
    for expected in [str(task.pk), task.title, foreign.name, "refused", "Nothing was changed"]:
        assert expected in message
    assert snapshot(task) == before


def test_claim_first_then_edit_uses_readiness_and_existing_claim(voice, project):
    _, grant = voice
    task = Task.objects.create(project=project, title="Claim then update")
    claim = call(grant, "claim_task", {"id": task.pk})
    assert claim.status_code == 200, claim.content
    assert claim.json()["result"]["claimed_by"] == "pm-router"
    assert claim.json()["result"]["status"] == "in_progress"
    changed = call(grant, "update_task", {"id": task.pk, "priority": -2})
    assert changed.status_code == 200, changed.content
    assert changed.json()["result"]["priority"] == -2
    assert not task.execution_attempts.exists()
    prerequisite = Task.objects.create(project=project, title="Not done")
    waiting = Task.objects.create(project=project, title="Waiting")
    waiting.depends_on.add(prerequisite)
    before = snapshot(waiting)
    assert call(grant, "claim_task", {"id": waiting.pk}).status_code == 409
    assert snapshot(waiting) == before


@pytest.mark.parametrize(
    "operation,payload",
    [
        ("update_task_status", {"status": "blocked"}),
        ("update_task_status", {"status": "done"}),
        ("update_task_status", {"status": "review", "result_summary": "  "}),
        ("update_task_status", {"status": "in_progress"}),
        ("update_task", {}),
        ("update_task", {"title": "  "}),
        ("update_task", {"priority": 2147483648}),
        ("update_task", {"claimed_by": "pm-router", "title": "Spoof"}),
        ("claim_task", {"agent": "foreign-worker"}),
    ],
)
def test_invalid_updates_leave_no_claim_or_audit(voice, project, operation, payload):
    _, grant = voice
    task = Task.objects.create(project=project, title="Validate first")
    before = snapshot(task)
    result = call(grant, operation, {"id": task.pk, **payload})
    assert result.status_code == 400, result.content
    assert snapshot(task) == before


@pytest.mark.parametrize("binding", ["", "unknown", "inactive"])
def test_missing_or_inactive_binding_fails_closed(voice, project, settings, binding):
    _, grant = voice
    if binding == "inactive":
        Agent.objects.filter(name="pm-router").update(is_active=False)
        binding = "pm-router"
    settings.VOICE_TASK_AGENT = binding
    task = Task.objects.create(project=project, title="No identity")
    before = snapshot(task)
    result = call(grant, "update_task", {"id": task.pk, "priority": 0})
    assert result.status_code == 403
    assert "VOICE_TASK_AGENT" in result.json()["detail"]
    assert snapshot(task) == before


def test_replay_rechecks_ownership_and_reports_current_status(voice, project):
    _, grant = voice
    task = Task.objects.create(project=project, title="Replay")
    payload = {"id": task.pk, "priority": 0}
    assert call(grant, "update_task", payload).status_code == 200
    foreign = Agent.objects.create(name="new-owner")
    services.claim_task(foreign, task.pk)
    before = snapshot(task)
    assert call(grant, "update_task", payload).status_code == 403
    assert snapshot(task) == before
    services.release_task(foreign, task.pk)
    services.claim_task(Agent.objects.get(name="pm-router"), task.pk)
    before_count = task.events.count()
    replay = call(grant, "update_task", payload)
    assert replay.status_code == 200, replay.content
    assert replay.json()["replayed"] is True
    assert replay.json()["result"]["status"] == "in_progress"
    assert task.events.count() == before_count


def test_update_endpoint_rejects_anonymous_and_foreign_origin(voice, project):
    _, grant = voice
    task = Task.objects.create(project=project, title="Protected")
    before = snapshot(task)
    assert Client().post("/api/v1/voice/tools/update_task").status_code == 401
    result = call(
        grant, "update_task", {"id": task.pk, "title": "No"}, HTTP_ORIGIN="https://foreign.test"
    )
    assert result.status_code == 403
    assert snapshot(task) == before


def test_owned_queued_task_mutation_preserves_queue(voice, project):
    _, grant = voice
    agent = Agent.objects.get(name="pm-router")
    task = Task.objects.create(project=project, title="Owner queued")
    services.claim_task(agent, task.pk)
    worker = services.provision_worker("router-machine", agent)
    plan = ProjectPlan.objects.create(project=project)
    card = PlanningCard.objects.create(plan=plan, task=task, title=task.title)
    job = PlanningJob.objects.create(plan=plan, card=card, worker=worker)
    result = call(grant, "update_task", {"id": task.pk, "description": "Requested edit"})
    assert result.status_code == 200, result.content
    job.refresh_from_db()
    assert job.status == "queued"
    assert job.snapshot == {}


def test_unresolved_attempt_blocks_unclaimed_task_update(voice, project):
    _, grant = voice
    agent = Agent.objects.create(name="attempt-owner")
    worker = services.provision_worker("attempt-worker", agent)
    task = Task.objects.create(project=project, title="Uncertain execution")
    task.execution_attempts.create(owner=agent, worker=worker, outcome="uncertain")
    before = snapshot(task)
    result = call(grant, "update_task", {"id": task.pk, "priority": 5})
    assert result.status_code == 403
    assert "attempt-owner" in result.json()["detail"]
    assert snapshot(task) == before


@pytest.mark.parametrize("execution_status", ["busy", "retry", "running", "idle"])
def test_standalone_session_execution_counts_as_started_after_claim_release(
    voice, project, execution_status
):
    _, grant = voice
    agent = Agent.objects.create(name="standalone-owner")
    worker = services.provision_worker("standalone-worker", agent)
    task = Task.objects.create(project=project, title="Standalone execution")
    session = WorkerSession.objects.create(
        worker=worker, remote_id="ses_standalone", execution_status=execution_status
    )
    task.execution_attempts.create(owner=agent, worker=worker, session=session, outcome="accepted")
    before = snapshot(task)
    result = call(grant, "update_task", {"id": task.pk, "priority": 5})
    if execution_status == "idle":
        assert result.status_code == 200, result.content
        assert result.json()["result"]["priority"] == 5
    else:
        assert result.status_code == 403, result.content
        assert "standalone-owner" in result.json()["detail"]
        assert snapshot(task) == before


def test_reasoning_tool_chain_claims_then_updates_and_receives_actual_result(
    voice, project, monkeypatch
):
    import json

    _, grant = voice
    task = Task.objects.create(project=project, title="Router chain")
    responses = iter(
        [
            completion(calls=[tool_call("claim_task", {"id": task.pk})]),
            completion(calls=[tool_call("update_task", {"id": task.pk, "priority": 0})]),
            completion(content=f"Task {task.pk}, Router chain, is in progress with priority zero."),
        ]
    )
    requests = []

    def provider(*args, **kwargs):
        requests.append(kwargs["json"])
        return next(responses)

    monkeypatch.setattr("coordinator.voice_runtime.httpx.request", provider)
    result = chat(grant, f"Claim task {task.pk} first, then set its priority to zero.")
    assert result.status_code == 200, result.content
    task.refresh_from_db()
    assert task.claimed_by.name == "pm-router" and task.priority == 0
    assert result.json()["events"] == [
        {"tool": "claim_task", "is_error": False},
        {"tool": "update_task", "is_error": False},
    ]
    last_tool = [item for item in requests[-1]["messages"] if item["role"] == "tool"][-1]
    data = json.loads(last_tool["content"])["result"]
    assert (data["id"], data["title"], data["status"], data["priority"]) == (
        task.pk,
        task.title,
        "in_progress",
        0,
    )


@pytest.mark.django_db(transaction=True)
def test_router_waits_for_task_lock_then_refuses_new_foreign_claim(project):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from django.db import close_old_connections, connection, transaction

    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL proves ownership recheck after a concurrent claim commits")
    agent = Agent.objects.create(name="router-concurrent")
    foreign = Agent.objects.create(name="foreign-concurrent")
    task = Task.objects.create(project=project, title="Concurrent claim")
    entered = Event()

    def update():
        close_old_connections()
        try:
            entered.set()
            with pytest.raises(services.TaskError, match="foreign-concurrent"):
                services.edit_task(
                    agent, task.pk, {"priority": 0}, human_actor="owner", allow_unstarted=True
                )
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with transaction.atomic():
            services.get_locked(task.pk)
            services.claim_task(foreign, task.pk)
            future = pool.submit(update)
            assert entered.wait(5)
            assert not future.done()
        future.result(timeout=10)
    task.refresh_from_db()
    assert task.priority == 100 and task.claimed_by == foreign
    assert task.events.count() == 1

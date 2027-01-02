"""Planning boundary and real sync-driven sequential orchestration."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.contrib.auth.models import User
from django.db import close_old_connections, connection, transaction
from django.test import Client
from django.utils import timezone

from coordinator import services
from coordinator.models import (
    Agent,
    PendingInteraction,
    PlanningCard,
    PlanningJob,
    ProjectPlan,
    Task,
    WorkerCommand,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup(project, agent_clients):
    staff = Client()
    staff.force_login(User.objects.create_user("planner", is_staff=True))
    agent = Agent.objects.get(name="alpha")
    worker = services.provision_worker("worker-a", agent)
    worker.connected = worker.stream_connected = True
    worker.last_sync_at = timezone.now()
    worker.default_model = {"providerID": "test", "modelID": "model"}
    worker.model_catalog = [worker.default_model]
    worker.agent_catalog = [
        {"name": "build", "mode": "primary"},
        {"name": "plan", "mode": "primary"},
    ]
    worker.save()
    plan = ProjectPlan.objects.create(
        project=project,
        default_worker=worker,
        directory="/workspace",
        context="Project architecture",
        instructions="Run relevant checks",
    )
    return staff, worker, plan


def mutate(staff, plan, operation, **values):
    plan.refresh_from_db()
    return staff.post(
        f"/api/projects/{plan.project.slug}/planning",
        {"revision": plan.revision, "operation": operation, **values},
        content_type="application/json",
    )


def card(plan, title="Build feature"):
    return PlanningCard.objects.create(
        plan=plan,
        title=title,
        description="Acceptance: works correctly",
        checklist=[{"text": "Verify", "done": False}],
        labels=["backend"],
    )


def sync(client, **values):
    return client.post(
        "/api/worker/sync",
        {
            "worker": "worker-a",
            "protocol_version": 1,
            "meta": {"connected": True, "streamConnected": True},
            "sessions": [],
            "updates": [],
            "events": [],
            "results": [],
            "pending": {"complete": True, "permissions": [], "questions": []},
            "cursor": {},
            **values,
        },
        content_type="application/json",
    )


def start(setup, client, count=2):
    staff, worker, plan = setup
    cards = [card(plan, f"Task {n}") for n in range(count)]
    for c in cards:
        response = mutate(staff, plan, "enqueue", card_id=c.pk, instructions="Implement carefully")
        assert response.status_code == 200, response.content
    assert mutate(staff, plan, "play").status_code == 200
    response = sync(client)
    assert response.status_code == 200, response.content
    command = response.json()["commands"][0]
    assert command["action"] == "create"
    return cards, command


def accept(client, command, sid="ses_planning"):
    response = sync(
        client,
        sessions=[{"id": sid, "directory": "/workspace"}],
        results=[
            {
                "commandID": command["id"],
                "status": "done",
                "result": {"id": sid},
            }
        ],
    )
    assert response.status_code == 200, response.content
    commands = response.json()["commands"]
    assert len(commands) == 1 and commands[0]["action"] == "prompt"
    prompt = commands[0]
    response = sync(
        client,
        results=[{"commandID": prompt["id"], "status": "done", "result": {"accepted": True}}],
    )
    assert response.status_code == 200, response.content
    assert response.json()["commands"] == []
    return prompt


def token(job):
    return re.search(r"token=([A-Za-z0-9_-]+)", job.prompt).group(1)


def test_sequential_sessions_completion_handoff_and_no_idle_advance(setup, agent_clients):
    staff, worker, plan = setup
    cards, command = start(setup, agent_clients[0])
    job = PlanningJob.objects.get(status="running")
    assert Task.objects.count() == 1
    prompt = accept(agent_clients[0], command)
    text = prompt["payload"]["text"]
    for expected in [
        "Project architecture",
        "Run relevant checks",
        "Acceptance:",
        "Verify",
        "Implement carefully",
    ]:
        assert expected in text
    assert prompt["payload"]["model"] == worker.default_model
    # Acceptance and idle snapshots never launch a second task.
    for _ in range(2):
        assert (
            sync(agent_clients[0], sessions=[{"id": "ses_planning", "status": "idle"}]).json()[
                "commands"
            ]
            == []
        )
    assert Task.objects.count() == 1
    # A different authenticated MCP identity can report only with this job capability.
    response = agent_clients[1].post(
        f"/api/planning/jobs/{job.pk}/report",
        {
            "token": token(job),
            "status": "done",
            "summary": "Backend ready; endpoint /login verified",
        },
        content_type="application/json",
    )
    assert response.status_code == 200, response.content
    response = sync(agent_clients[0])
    assert response.status_code == 200, response.content
    assert len(response.json()["commands"]) == 1
    job.refresh_from_db()
    assert job.status == "completed"
    next_job = PlanningJob.objects.get(status="running")
    assert next_job.card_id == cards[1].pk
    assert "endpoint /login verified" in next_job.prompt
    assert Task.objects.count() == 2
    # Durable state: freshly loaded rows and the next sync retain the current job.
    assert sync(agent_clients[0]).json()["commands"] == []
    assert PlanningJob.objects.filter(status="running").count() == 1


def test_project_agent_default_and_per_task_agent_model_overrides(setup, agent_clients):
    staff, worker, plan = setup
    current = staff.get(f"/api/projects/{plan.project.slug}/planning").json()["settings"]
    response = mutate(
        staff,
        plan,
        "settings",
        settings={
            **current,
            "worker": worker.name,
            "agent": "plan",
        },
    )
    assert response.status_code == 200, response.content
    plan.refresh_from_db()
    assert plan.agent == "plan"
    assert plan.model is None
    override = card(plan, "Use a specific runner configuration")
    override.agent = "build"
    override.model = {"providerID": "test", "modelID": "model"}
    override.save()
    inherited = card(plan, "Use project defaults")
    for c in (override, inherited):
        assert (
            mutate(staff, plan, "enqueue", card_id=c.pk, instructions="Execute").status_code == 200
        )
    jobs = {job.card_id: job for job in PlanningJob.objects.all()}
    assert jobs[override.pk].snapshot["agent"] == "build"
    assert jobs[override.pk].snapshot["model"] == override.model
    assert jobs[inherited.pk].snapshot["agent"] == "plan"
    assert jobs[inherited.pk].snapshot["model"] == worker.default_model
    # Per-task choices never rewrite the project defaults.
    plan.refresh_from_db()
    assert plan.agent == "plan"
    assert plan.model is None
    assert PlanningCard.objects.get(pk=override.pk).agent == "build"
    # The session's first prompt starts with the selected agent and model.
    assert mutate(staff, plan, "play").status_code == 200
    command = sync(agent_clients[0]).json()["commands"][0]
    prompt = accept(agent_clients[0], command)
    assert prompt["payload"]["agent"] == "build"
    assert prompt["payload"]["model"] == override.model
    assert "Use a specific runner configuration" in prompt["payload"]["text"]


def test_unknown_agent_is_rejected_for_project_and_task(setup):
    staff, worker, plan = setup
    current = staff.get(f"/api/projects/{plan.project.slug}/planning").json()["settings"]
    response = mutate(
        staff,
        plan,
        "settings",
        settings={**current, "worker": worker.name, "agent": "not-installed"},
    )
    assert response.status_code == 400
    c = card(plan)
    response = mutate(
        staff,
        plan,
        "card",
        card={**editable_card_values(c), "agent": "not-installed"},
    )
    assert response.status_code == 400
    response = mutate(staff, plan, "enqueue", card_id=c.pk)
    assert response.status_code == 200


def test_card_worker_overrides_project_default_worker(setup, agent_clients):
    staff, worker, plan = setup
    plan.agent = "plan"  # a project default that worker-b does not report
    plan.save()
    other = services.provision_worker("worker-b", Agent.objects.get(name="beta"))
    other.connected = other.stream_connected = True
    other.last_sync_at = timezone.now()
    other.default_model = {"providerID": "codex", "modelID": "gpt"}
    other.model_catalog = [other.default_model]
    other.agent_catalog = [{"name": "review", "mode": "primary"}]
    other.save()
    c = card(plan, "Run on the other worker")
    # Agent and model are validated against the card's worker, not the project's.
    rejected = mutate(
        staff,
        plan,
        "card",
        card={**editable_card_values(c), "worker": other.name, "agent": "build"},
    )
    assert rejected.status_code == 400
    assert "card's worker" in rejected.json()["detail"]
    unknown = mutate(staff, plan, "card", card={**editable_card_values(c), "worker": "nope"})
    assert unknown.status_code == 400
    response = mutate(
        staff,
        plan,
        "card",
        card={**editable_card_values(c), "worker": other.name, "agent": "review"},
    )
    assert response.status_code == 200, response.content
    row = next(r for r in response.json()["cards"] if r["id"] == c.pk)
    assert row["worker"] == "worker-b"
    inherited = card(plan, "Run on the project worker")
    defaults = card(plan, "Worker-b with its own defaults")
    defaults.worker = other
    defaults.save()
    for pk in (c.pk, inherited.pk, defaults.pk):
        assert mutate(staff, plan, "enqueue", card_id=pk).status_code == 200
    jobs = {job.card_id: job for job in PlanningJob.objects.all()}
    assert jobs[c.pk].worker == other
    assert jobs[c.pk].snapshot["model"] == other.default_model
    assert jobs[c.pk].snapshot["agent"] == "review"
    assert jobs[inherited.pk].worker == worker
    assert jobs[inherited.pk].snapshot["agent"] == "plan"
    # Project agent/model defaults don't leak onto another worker.
    assert jobs[defaults.pk].snapshot["agent"] == ""
    assert jobs[defaults.pk].snapshot["model"] == other.default_model
    # The project default is untouched by the per-card choice.
    plan.refresh_from_db()
    assert plan.default_worker == worker
    # The queue launches the first job on its own worker, owned by that worker's agent.
    assert mutate(staff, plan, "play").status_code == 200
    assert sync(agent_clients[0]).json()["commands"] == []
    command = sync(agent_clients[1], worker="worker-b").json()["commands"][0]
    assert command["action"] == "create"
    task = PlanningCard.objects.get(pk=c.pk).task
    assert task.claimed_by.name == "beta"


def test_card_edits_reach_queued_job_but_not_running_job(setup, agent_clients):
    """#321: a card queued before its worker/model was chosen runs with the choice."""
    staff, worker, plan = setup
    other = services.provision_worker("worker-b", Agent.objects.get(name="beta"))
    other.connected = other.stream_connected = True
    other.last_sync_at = timezone.now()
    chosen = {"providerID": "openai", "modelID": "gpt"}
    other.default_model = {"providerID": "codex", "modelID": "default"}
    other.model_catalog = [other.default_model, chosen]
    other.save()
    first, later = card(plan, "Already running"), card(plan, "Queued then edited")
    for c in (first, later):
        assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert PlanningJob.objects.get(card=later).worker == worker
    assert mutate(staff, plan, "play").status_code == 200
    create = sync(agent_clients[0]).json()["commands"][0]
    assert create["action"] == "create"
    accept(agent_clients[0], create)
    running = PlanningJob.objects.get(card=first)
    assert running.status == "running"
    # Choose another worker/model on both cards after they were queued.
    for c in (first, later):
        response = mutate(
            staff,
            plan,
            "card",
            card={
                **editable_card_values(c),
                "title": f"{c.title} (edited)",
                "worker": other.name,
                "model": chosen,
            },
        )
        assert response.status_code == 200, response.content
    queued = PlanningJob.objects.get(card=later)
    assert queued.status == "queued"
    assert queued.worker == other
    assert queued.snapshot["model"] == chosen
    assert queued.snapshot["title"] == "Queued then edited (edited)"
    # Project settings captured at enqueue stay frozen.
    assert queued.snapshot["directory"] == "/workspace"
    assert queued.snapshot["context"] == "Project architecture"
    # The running job keeps the worker/model its session was started with.
    running.refresh_from_db()
    assert running.worker == worker
    assert running.snapshot["model"] == worker.default_model
    # Once the first job completes, the edited job starts on worker-b with the model.
    services.update_status(worker.agent, running.attempt.task_id, "done", result_summary="ok")
    sync(agent_clients[0])
    command = sync(agent_clients[1], worker="worker-b").json()["commands"][0]
    assert command["action"] == "create"
    assert command["payload"]["model"] == chosen


def test_card_edit_rejected_when_queued_job_cannot_use_it(setup):
    staff, worker, plan = setup
    c = card(plan)
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    worker.is_enabled = False
    worker.save()
    response = mutate(staff, plan, "card", card={**editable_card_values(c), "title": "New"})
    assert response.status_code == 400
    assert "not enabled" in response.json()["detail"]
    assert PlanningCard.objects.get(pk=c.pk).title == "Build feature"


def test_card_worker_runs_without_a_project_default(setup):
    staff, worker, plan = setup
    plan.default_worker = None
    plan.save()
    c = card(plan)
    response = mutate(staff, plan, "enqueue", card_id=c.pk)
    assert response.status_code == 400
    assert (
        mutate(
            staff, plan, "card", card={**editable_card_values(c), "worker": worker.name}
        ).status_code
        == 200
    )
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert PlanningJob.objects.get().worker == worker


def editable_card_values(c):
    return {
        "id": c.pk,
        "title": c.title,
        "description": c.description,
        "column": c.column,
        "labels": c.labels,
        "checklist": c.checklist,
        "instructions": c.instructions,
        "agent": c.agent,
        "model": c.model,
    }


def test_worker_sync_publishes_agent_catalog(setup, agent_clients):
    _, worker, _ = setup
    response = sync(
        agent_clients[0],
        meta={
            "connected": True,
            "streamConnected": True,
            "agents": [
                {"name": "build", "mode": "primary", "builtIn": True},
                {"name": "plan"},
                {"name": ""},
                "not-an-object",
            ],
        },
    )
    assert response.status_code == 200, response.content
    worker.refresh_from_db()
    assert worker.agent_catalog == [
        {"name": "build", "mode": "primary", "builtIn": True},
        {"name": "plan"},
    ]
    worker_detail = agent_clients[0].get("/api/workers/worker-a").json()
    assert worker_detail["agents"] == worker.agent_catalog


def test_pause_finishes_current_without_advancing_and_settings_are_frozen(setup, agent_clients):
    staff, worker, plan = setup
    cards, command = start(setup, agent_clients[0])
    job = PlanningJob.objects.get(status="running")
    accept(agent_clients[0], command)
    assert mutate(staff, plan, "pause").status_code == 200
    ProjectPlan.objects.filter(pk=plan.pk).update(context="New architecture", directory="/new")
    services.update_status(worker.agent, job.attempt.task_id, "done", result_summary="Verified")
    assert sync(agent_clients[0]).json()["commands"] == []
    job.refresh_from_db()
    assert job.status == "completed"
    assert mutate(staff, plan, "play").status_code == 200
    response = sync(agent_clients[0])
    assert response.json()["commands"][0]["payload"]["directory"] == "/workspace"
    next_job = PlanningJob.objects.get(status="running")
    assert "Project architecture" in next_job.prompt and "New architecture" not in next_job.prompt


def test_question_pauses_queue_and_requires_explicit_resume(setup, agent_clients):
    staff, worker, plan = setup
    _, command = start(setup, agent_clients[0])
    accept(agent_clients[0], command)
    response = sync(
        agent_clients[0],
        pending={
            "complete": True,
            "permissions": [],
            "questions": [
                {
                    "id": "q1",
                    "sessionID": "ses_planning",
                    "questions": [
                        {
                            "header": "Choice",
                            "question": "Which?",
                            "options": [{"label": "A", "description": "A"}],
                        }
                    ],
                }
            ],
        },
    )
    assert response.status_code == 200, response.content
    plan.refresh_from_db()
    assert not plan.playing and "input" in plan.pause_reason
    old = timezone.now() - timedelta(minutes=16)
    Task.objects.update(heartbeat_at=old)
    assert services.release_stale_tasks() == 0
    sync(agent_clients[0])
    assert services.release_stale_tasks() == 0
    PendingInteraction.objects.update(last_seen_at=old, resolved_at=old)
    assert services.release_stale_tasks() == 1
    assert not ProjectPlan.objects.get(pk=plan.pk).playing


def test_uncertain_and_stop_require_resolution_before_next_task(setup, agent_clients):
    staff, worker, plan = setup
    _, command = start(setup, agent_clients[0])
    response = sync(
        agent_clients[0],
        results=[
            {
                "commandID": command["id"],
                "status": "error",
                "error": "Delivery uncertain after restart",
            }
        ],
    )
    assert response.status_code == 200, response.content
    assert not response.json()["commands"]
    job = PlanningJob.objects.get(status="failed")
    assert mutate(staff, plan, "play").status_code == 200
    assert sync(agent_clients[0]).json()["commands"] == []
    assert Task.objects.count() == 1
    assert not ProjectPlan.objects.get(pk=plan.pk).playing
    services.resolve_worker_command(
        WorkerCommand.objects.get(pk=command["id"]), "error", error="Inspected; no execution"
    )
    services.update_status(None, job.attempt.task_id, "cancelled", human_actor="planner")
    mutate(staff, plan, "play")
    assert sync(agent_clients[0]).json()["commands"][0]["action"] == "create"


def test_stop_interrupts_and_does_not_replay_prompt(setup, agent_clients):
    staff, worker, plan = setup
    _, command = start(setup, agent_clients[0])
    accept(agent_clients[0], command)
    assert mutate(staff, plan, "stop").status_code == 200
    response = sync(agent_clients[0])
    assert [c["action"] for c in response.json()["commands"]] == ["interrupt"]
    assert sync(agent_clients[0]).json()["commands"] == []
    assert Task.objects.count() == 1


def test_board_edit_conflicts_auth_csrf_and_capability_scope(setup, agent_clients):
    staff, worker, plan = setup
    url = f"/api/projects/{plan.project.slug}/planning"
    assert Client().get(url).status_code == 401
    assert agent_clients[0].get(url).status_code == 403
    csrf = Client(enforce_csrf_checks=True)
    csrf.force_login(User.objects.get(username="planner"))
    assert (
        csrf.post(
            url, {"operation": "play", "revision": 0}, content_type="application/json"
        ).status_code
        == 403
    )
    response = mutate(
        staff,
        plan,
        "card",
        card={
            "title": "New card",
            "description": "",
            "column": "Backlog",
            "labels": [],
            "checklist": [],
            "instructions": "",
        },
    )
    assert response.status_code == 200, response.content
    stale = staff.post(url, {"operation": "play", "revision": 0}, content_type="application/json")
    assert stale.status_code == 409
    _, command = start(setup, agent_clients[0], count=1)
    job = PlanningJob.objects.get(status="running")
    report_url = f"/api/planning/jobs/{job.pk}/report"
    bad = agent_clients[1].post(
        report_url,
        {"token": "x" * 43, "status": "done", "summary": "Fake"},
        content_type="application/json",
    )
    assert bad.status_code == 404
    heartbeat = agent_clients[1].post(
        report_url, {"token": token(job), "status": "heartbeat"}, content_type="application/json"
    )
    assert heartbeat.status_code == 200
    assert job.report_token_hash != token(job)
    assert "report_token_hash" not in staff.get(url).json()["jobs"][0]


def test_large_prompts_with_handoffs_are_sent_whole(setup, agent_clients):
    """No first-prompt size limit: large settings plus handoffs launch untruncated."""
    staff, worker, plan = setup
    plan.context = "c" * 25000
    plan.instructions = "i" * 8000
    plan.save()
    cards, command = start(setup, agent_clients[0])
    job = PlanningJob.objects.get(status="running")
    delivered = accept(agent_clients[0], command)["payload"]["text"]
    # The worker receives the whole prompt, protocol (with the job token) included.
    assert len(delivered) > 33000 and delivered == job.prompt
    assert delivered.endswith("complete the task through the planning queue.")
    response = agent_clients[1].post(
        f"/api/planning/jobs/{job.pk}/report",
        {"token": token(job), "status": "done", "summary": "HANDOFF " + "s" * 1990},
        content_type="application/json",
    )
    assert response.status_code == 200, response.content
    assert sync(agent_clients[0]).status_code == 200
    next_job = PlanningJob.objects.get(status="running")
    assert next_job.card_id == cards[1].pk
    assert len(next_job.prompt) > 35000
    assert "HANDOFF " + "s" * 1990 in next_job.prompt


@pytest.mark.django_db(transaction=True)
def test_parallel_ticks_create_exactly_one_session(project):
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL verifies concurrent orchestration row locks")
    agent = Agent.objects.create(name="runner")
    worker = services.provision_worker("worker-a", agent)
    worker.connected = worker.stream_connected = True
    worker.last_sync_at = timezone.now()
    worker.save()
    plan = ProjectPlan.objects.create(project=project, default_worker=worker, playing=True)
    c = card(plan)
    services.mutate_planning(
        project, "planner", {"operation": "enqueue", "revision": 0, "card_id": c.pk}
    )
    barrier = Barrier(2)

    def tick():
        close_old_connections()
        try:
            barrier.wait(timeout=5)
            with transaction.atomic():
                services.tick_planning_queues(worker)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: tick(), range(2)))
    assert WorkerCommand.objects.filter(action="create").count() == 1
    assert PlanningJob.objects.filter(status="running").count() == 1


# --- Hand-off mode before launch (#137) -------------------------------------


def settings_now(staff, plan):
    return staff.get(f"/api/projects/{plan.project.slug}/planning").json()["settings"]


def set_project_handoff(staff, plan, mode):
    return mutate(
        staff,
        plan,
        "settings",
        settings={
            **settings_now(staff, plan),
            "worker": plan.default_worker.name,
            "handoff_mode": mode,
        },
    )


def test_project_handoff_default_and_per_card_override(setup, agent_clients):
    staff, worker, plan = setup
    # The default is off, so nothing changes for projects that never set it.
    assert settings_now(staff, plan)["handoff_mode"] == "off"
    assert set_project_handoff(staff, plan, "semi_auto").status_code == 200
    plan.refresh_from_db()
    assert plan.handoff_mode == "semi_auto"
    assert settings_now(staff, plan)["handoff_mode"] == "semi_auto"

    inherited = card(plan, "Inherits the project default")
    overridden = card(plan, "Opted back out")
    assert (
        mutate(
            staff,
            plan,
            "card",
            card={**editable_card_values(overridden), "handoff_mode": "off"},
        ).status_code
        == 200
    )
    overridden.refresh_from_db()
    assert overridden.handoff_mode == "off"
    # Blank keeps inheriting rather than freezing today's project default.
    assert PlanningCard.objects.get(pk=inherited.pk).handoff_mode == ""

    read = staff.get(f"/api/projects/{plan.project.slug}/planning").json()
    cards = {row["id"]: row for row in read["cards"]}
    assert cards[inherited.pk]["handoff_mode"] == ""
    assert cards[inherited.pk]["effective_handoff_mode"] == "semi_auto"
    assert cards[overridden.pk]["handoff_mode"] == "off"
    assert cards[overridden.pk]["effective_handoff_mode"] == "off"

    for c in (inherited, overridden):
        assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    jobs = {job.card_id: job for job in PlanningJob.objects.all()}
    assert jobs[inherited.pk].snapshot["handoff_mode"] == "semi_auto"
    assert jobs[overridden.pk].snapshot["handoff_mode"] == "off"


def test_launching_a_card_creates_its_task_with_the_resolved_mode(setup, agent_clients):
    staff, worker, plan = setup
    assert set_project_handoff(staff, plan, "semi_auto").status_code == 200
    c = card(plan, "Unattended work")
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert mutate(staff, plan, "play").status_code == 200
    assert sync(agent_clients[0]).json()["commands"][0]["action"] == "create"
    c.refresh_from_db()
    # The flag must be on the task the runner actually claimed, not just the job.
    assert Task.objects.get(pk=c.task_id).handoff_mode == "semi_auto"


def test_card_handoff_edit_reaches_a_queued_job_before_it_starts(setup):
    staff, worker, plan = setup
    c = card(plan, "Changed my mind")
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert PlanningJob.objects.get(card=c).snapshot["handoff_mode"] == "off"
    assert (
        mutate(
            staff,
            plan,
            "card",
            card={**editable_card_values(c), "handoff_mode": "semi_auto"},
        ).status_code
        == 200
    )
    assert PlanningJob.objects.get(card=c).snapshot["handoff_mode"] == "semi_auto"


def test_relaunching_a_card_applies_and_audits_the_queued_mode(setup, agent_clients):
    staff, worker, plan = setup
    c = card(plan, "Re-run with approvals on")
    # Attach through create_task, which otherwise mints its own board card.
    existing = services.create_task(agent=None, project=plan.project, title="Existing", card=c)
    c.refresh_from_db()
    assert c.task_id == existing.pk and existing.handoff_mode == "off"
    c.handoff_mode = "semi_auto"
    c.save()
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert mutate(staff, plan, "play").status_code == 200
    assert sync(agent_clients[0]).json()["commands"][0]["action"] == "create"
    existing.refresh_from_db()
    assert existing.handoff_mode == "semi_auto"
    note = existing.events.filter(message__contains="Hand-off mode").get()
    assert "off -> semi_auto" in note.message


def test_invalid_handoff_mode_is_rejected_for_project_and_card(setup):
    staff, worker, plan = setup
    assert set_project_handoff(staff, plan, "full_auto").status_code == 400
    plan.refresh_from_db()
    assert plan.handoff_mode == "off"
    c = card(plan, "Unchanged")
    rejected = mutate(
        staff,
        plan,
        "card",
        card={**editable_card_values(c), "handoff_mode": "full_auto"},
    )
    assert rejected.status_code == 400
    c.refresh_from_db()
    assert c.handoff_mode == ""


def expired_job(setup, client):
    _, command = start(setup, client, count=1)
    accept(client, command)
    job = PlanningJob.objects.get(status="running")
    Task.objects.filter(pk=job.attempt.task_id).update(
        heartbeat_at=timezone.now() - timedelta(minutes=16)
    )
    assert services.release_stale_tasks() == 1
    return job


@pytest.mark.parametrize("status", ["heartbeat", "done", "blocked", "review"])
def test_expired_job_recovers_only_its_own_claim(setup, agent_clients, status):
    job = expired_job(setup, agent_clients[0])
    url = f"/api/planning/jobs/{job.pk}/report"
    task = job.attempt.task

    def report(key):
        return agent_clients[1].post(
            url,
            {"token": key, "status": status, "summary": "Checked"},
            content_type="application/json",
        )

    assert report("x" * 43).status_code == 404
    task.refresh_from_db()
    assert task.is_ready
    assert report(token(job)).status_code == 200
    task.refresh_from_db()
    assert task.expired_job_id is None
    assert task.status == ("in_progress" if status == "heartbeat" else status)
    if status != "done":
        assert task.claimed_by_id == job.attempt.owner_id
    assert (
        task.events.filter(event_type="note", message__contains="restored expired claim").count()
        == 1
    )


def test_expired_report_cannot_steal_or_reverse_release(setup, agent_clients):
    job = expired_job(setup, agent_clients[0])
    task = job.attempt.task
    other = Agent.objects.exclude(pk=job.attempt.owner_id).first()
    services.claim_task(other, task.pk)
    for expected in (other, None):
        response = agent_clients[1].post(
            f"/api/planning/jobs/{job.pk}/report",
            {"token": token(job), "status": "done", "summary": "Late"},
            content_type="application/json",
        )
        assert response.status_code == 409
        task.refresh_from_db()
        assert task.claimed_by == expected
        if expected:
            services.release_task(other, task.pk, "Returning to queue")


def test_expired_report_respects_new_dependencies(setup, agent_clients):
    job = expired_job(setup, agent_clients[0])
    task = job.attempt.task
    task.depends_on.add(Task.objects.create(project=task.project, title="Prerequisite"))
    with pytest.raises(services.TaskError, match="dependencies"):
        services.report_planning_job(job.attempt.owner, job.pk, token(job), "heartbeat")
    task.refresh_from_db()
    assert task.claimed_by_id is None

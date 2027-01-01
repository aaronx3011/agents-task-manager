"""Operator queue control: remove any job, reset a queue, the removed status.

The operator must never be stuck: any queued, running or failed job can be taken
out of a project queue whatever its worker's connectivity, and the task it held
becomes "removed" (unclaimed, re-queueable, never auto-claimed).
"""

import re
from datetime import timedelta

import pytest
from django.utils import timezone

from coordinator import services
from coordinator.models import (
    PlanningJob,
    ProjectPlan,
    Task,
    TaskExecutionAttempt,
    Worker,
    WorkerCommand,
)

from . import test_planning as planning

accept, card, mutate, start, sync = (
    planning.accept,
    planning.card,
    planning.mutate,
    planning.start,
    planning.sync,
)
setup = planning.setup  # shared pytest fixture: staff client, online worker, plan

pytestmark = pytest.mark.django_db


def set_status(client, task, status, **values):
    return client.post(
        f"/api/tasks/{task.pk}/status",
        {"status": status, **values},
        content_type="application/json",
    )


def go_offline(worker):
    Worker.objects.filter(pk=worker.pk).update(last_sync_at=timezone.now() - timedelta(minutes=10))


def test_remove_running_job_before_session_exists_unblocks_queue(setup, agent_clients):
    staff, worker, plan = setup
    _, create = start(setup, agent_clients[0])
    job = PlanningJob.objects.get(status="running")
    task = job.attempt.task
    go_offline(worker)
    # Previously refused ("Session creation is still in flight").
    response = mutate(staff, plan, "remove", job_id=job.pk)
    assert response.status_code == 200, response.content
    job.refresh_from_db()
    task.refresh_from_db()
    assert job.status == "cancelled" and "Removed (running)" in job.detail
    assert task.status == Task.Status.REMOVED and task.claimed_by is None
    attempt = TaskExecutionAttempt.objects.get(pk=job.attempt_id)
    assert attempt.outcome == TaskExecutionAttempt.Outcome.ERROR
    # The queue keeps playing: the next card starts as soon as the worker is back.
    assert ProjectPlan.objects.get(pk=plan.pk).playing
    commands = sync(agent_clients[0]).json()["commands"]
    assert [c["action"] for c in commands] == ["create"]
    assert commands[0]["id"] != create["id"]


def test_remove_running_job_with_session_interrupts_and_releases(setup, agent_clients):
    staff, worker, plan = setup
    _, create = start(setup, agent_clients[0])
    accept(agent_clients[0], create)
    job = PlanningJob.objects.get(status="running")
    assert mutate(staff, plan, "remove", job_id=job.pk).status_code == 200
    task = Task.objects.get(pk=job.attempt.task_id)
    assert task.status == Task.Status.REMOVED
    actions = {c["action"] for c in sync(agent_clients[0]).json()["commands"]}
    assert {"interrupt", "create"} <= actions


def test_remove_running_job_on_offline_worker_still_succeeds(setup, agent_clients):
    staff, worker, plan = setup
    _, create = start(setup, agent_clients[0])
    accept(agent_clients[0], create)
    go_offline(worker)
    job = PlanningJob.objects.get(status="running")
    assert mutate(staff, plan, "remove", job_id=job.pk).status_code == 200
    job.refresh_from_db()
    assert job.status == "cancelled" and "session not interrupted" in job.detail


def test_failed_job_no_longer_holds_queue_after_remove(setup, agent_clients):
    staff, worker, plan = setup
    _, create = start(setup, agent_clients[0])
    accept(agent_clients[0], create)
    assert mutate(staff, plan, "stop").status_code == 200
    failed = PlanningJob.objects.get(status="failed")
    sync(agent_clients[0])  # deliver the interrupt
    mutate(staff, plan, "play")
    assert not [c for c in sync(agent_clients[0]).json()["commands"] if c["action"] == "create"]
    assert mutate(staff, plan, "remove", job_id=failed.pk).status_code == 200
    assert Task.objects.get(pk=failed.attempt.task_id).status == Task.Status.REMOVED
    assert mutate(staff, plan, "play").status_code == 200
    assert [c["action"] for c in sync(agent_clients[0]).json()["commands"]] == ["create"]


def test_reset_clears_every_live_job_and_pauses(setup, agent_clients):
    staff, worker, plan = setup
    start(setup, agent_clients[0], count=3)
    response = mutate(staff, plan, "reset")
    assert response.status_code == 200, response.content
    assert not PlanningJob.objects.filter(status__in=["queued", "running", "failed"]).exists()
    plan.refresh_from_db()
    assert not plan.playing and "Queue reset" in plan.pause_reason
    assert set(Task.objects.values_list("status", flat=True)) == {Task.Status.REMOVED}
    # Queued cards never launched have no task; they can be queued again.
    for c in plan.cards.all():
        assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200


def test_archive_card_with_live_work_removes_it(setup, agent_clients):
    staff, worker, plan = setup
    cards, _ = start(setup, agent_clients[0])
    running = cards[0]
    assert mutate(staff, plan, "archive", card_id=running.pk).status_code == 200
    running.refresh_from_db()
    assert running.archived
    assert running.task.status == Task.Status.REMOVED
    assert not running.jobs.filter(status__in=["queued", "running"]).exists()


def test_removed_task_is_claimable_explicitly_but_never_auto_claimed(setup, agent_clients, project):
    staff, worker, plan = setup
    task = services.create_task(None, project, "Removed work", human_actor="planner")
    assert set_status(staff, task, "removed", reason="not now").status_code == 200
    task.refresh_from_db()
    assert task.status == Task.Status.REMOVED
    assert agent_clients[1].post("/api/tasks/next").status_code == 404
    assert Task.objects.get(pk=task.pk).status == Task.Status.REMOVED
    claimed = agent_clients[1].post(f"/api/tasks/{task.pk}/claim")
    assert claimed.status_code == 200, claimed.content
    assert Task.objects.get(pk=task.pk).status == Task.Status.IN_PROGRESS


def test_reopen_removed_task_and_agents_cannot_remove(setup, agent_clients, project):
    staff, worker, plan = setup
    task = services.create_task(None, project, "Some work", human_actor="planner")
    services.claim_task(worker.agent, task.pk)
    assert set_status(agent_clients[0], task, "removed").status_code == 403
    assert set_status(staff, task, "pending").status_code == 409
    assert set_status(staff, task, "removed").status_code == 200
    reopened = set_status(staff, task, "pending")
    assert reopened.status_code == 200, reopened.content
    task.refresh_from_db()
    assert task.status == Task.Status.PENDING and task.claimed_by is None
    assert Task.objects.ready().filter(pk=task.pk).exists()
    assert Task.objects.filter(status="removed").count() == 0


def test_removing_a_running_task_drops_its_job_and_queue_continues(setup, agent_clients):
    staff, worker, plan = setup
    _, create = start(setup, agent_clients[0])
    accept(agent_clients[0], create)
    job = PlanningJob.objects.get(status="running")
    assert set_status(staff, job.attempt.task, "removed").status_code == 200
    job.refresh_from_db()
    assert job.status == "cancelled"
    assert ProjectPlan.objects.get(pk=plan.pk).playing
    actions = [c["action"] for c in sync(agent_clients[0]).json()["commands"]]
    assert "create" in actions


def test_requeueing_a_removed_tasks_card_launches_it_again(setup, agent_clients):
    staff, worker, plan = setup
    cards, create = start(setup, agent_clients[0], count=1)
    job = PlanningJob.objects.get(status="running")
    assert mutate(staff, plan, "remove", job_id=job.pk).status_code == 200
    assert mutate(staff, plan, "enqueue", card_id=cards[0].pk).status_code == 200
    assert mutate(staff, plan, "play").status_code == 200
    commands = sync(agent_clients[0]).json()["commands"]
    assert [c["action"] for c in commands] == ["create"]
    cards[0].refresh_from_db()
    task = Task.objects.get(pk=cards[0].task_id)
    assert task.status == Task.Status.IN_PROGRESS


def test_waiting_reason_explains_offline_worker(setup, agent_clients):
    staff, worker, plan = setup
    c = card(plan)
    assert mutate(staff, plan, "enqueue", card_id=c.pk).status_code == 200
    assert mutate(staff, plan, "play").status_code == 200
    go_offline(worker)
    board = staff.get(f"/api/projects/{plan.project.slug}/planning").json()
    assert "worker-a" in board["waiting_reason"] and "offline" in board["waiting_reason"]
    Worker.objects.filter(pk=worker.pk).update(last_sync_at=timezone.now())
    board = staff.get(f"/api/projects/{plan.project.slug}/planning").json()
    assert board["waiting_reason"] == ""


def test_removal_cancels_undelivered_commands(setup, agent_clients):
    staff, worker, plan = setup
    start(setup, agent_clients[0])
    job = PlanningJob.objects.get(status="running")
    WorkerCommand.objects.filter(pk=job.attempt.create_command_id).update(status="queued")
    assert mutate(staff, plan, "remove", job_id=job.pk).status_code == 200
    command = WorkerCommand.objects.get(pk=job.attempt.create_command_id)
    assert command.status == "error" and "Cancelled before delivery" in command.error


def expire(client, setup):
    _, create = start(setup, client)
    accept(client, create)
    job = PlanningJob.objects.get(status="running")
    Task.objects.filter(pk=job.attempt.task_id).update(
        heartbeat_at=timezone.now() - timedelta(minutes=16)
    )
    assert services.release_stale_tasks() == 1
    return job


def test_expired_claim_waits_for_operator_and_play_restores_it(setup, agent_clients):
    staff, worker, plan = setup
    job = expire(agent_clients[0], setup)
    sync(agent_clients[0])
    plan.refresh_from_db()
    job.refresh_from_db()
    assert job.status == "running" and not plan.playing and "timed out" in plan.pause_reason
    assert mutate(staff, plan, "play").status_code == 200
    task = Task.objects.get(pk=job.attempt.task_id)
    assert task.claimed_by_id == job.attempt.owner_id and task.expired_job_id is None
    assert sync(agent_clients[0]).json()["commands"] == []  # no second session


@pytest.mark.parametrize("how", ["job", "task"])
def test_removed_work_cannot_be_reclaimed_by_its_expired_job(setup, agent_clients, how):
    staff, worker, plan = setup
    job = expire(agent_clients[0], setup)
    task = job.attempt.task
    if how == "job":
        assert mutate(staff, plan, "remove", job_id=job.pk).status_code == 200
    else:
        assert set_status(staff, task, "removed").status_code == 200
    job.refresh_from_db()
    token = re.search(r"token=([\w-]+)", job.prompt).group(1)
    late = agent_clients[0].post(
        f"/api/planning/jobs/{job.pk}/report",
        {"token": token, "status": "done", "summary": "Late"},
        content_type="application/json",
    )
    assert late.status_code == 409
    task.refresh_from_db()
    assert task.status == Task.Status.REMOVED
    assert task.claimed_by_id is None and task.expired_job_id is None


def test_admin_can_remove_a_claimed_task(setup, project):
    staff, worker, plan = setup
    task = services.create_task(None, project, "Claimed work", human_actor="planner")
    services.claim_task(worker.agent, task.pk)
    task.refresh_from_db()
    task.status = Task.Status.REMOVED
    services.admin_save_task(task, ["status"], [], "planner")
    task.refresh_from_db()
    assert task.status == Task.Status.REMOVED and task.claimed_by_id is None

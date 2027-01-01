"""Development-only public HTTP acceptance, run inside the deployed API container.

Run `python scripts/verify_router_task_updates_deployment.py` with Django's
environment. Uses an existing owner's login and the configured existing Agent;
never provisions users, API keys or passwords. Session/capability values remain
in memory and are never included in evidence. Synthetic tasks are retained with
terminal statuses and audited evidence; no existing work is changed or launched.
"""

import json
import os
import sys
import uuid
from pathlib import Path

import django
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402

from accounts.models import Role, UserProfile  # noqa: E402
from coordinator import services  # noqa: E402
from coordinator.models import Agent, Task  # noqa: E402


def main():
    origin = "https://atm.aaron-henriquez.com"
    assert settings.VOICE_PUBLIC_ORIGIN.rstrip("/") == origin
    assert settings.VOICE_TASK_AGENT == "opencode-local"
    actor = Agent.objects.get(name=settings.VOICE_TASK_AGENT, is_active=True)
    foreign = Agent.objects.get(name="bridge-aaron-macbook", is_active=True)
    assert actor != foreign
    user = (
        UserProfile.objects.select_related("user")
        .get(role=Role.OWNER, user__username="aaronx3011", user__is_active=True)
        .user
    )
    run = uuid.uuid4().hex[:10]
    evidence = {"run": run, "origin": origin, "agent": actor.name, "checks": []}
    created = []
    login = Client()
    login.force_login(user)
    grant_id = None
    with httpx.Client(
        base_url=origin,
        cookies={settings.SESSION_COOKIE_NAME: login.session.session_key},
        headers={"Origin": origin},
        timeout=180,
        follow_redirects=False,
    ) as browser:
        csrf = browser.get("/api/v1/auth/csrf")
        assert csrf.status_code == 200, csrf.status_code
        browser.headers["X-CSRFToken"] = csrf.json()["csrfToken"]
        status = browser.get("/api/v1/voice/status")
        assert status.status_code == 200 and status.json()["configured"]
        evidence["policy_version"] = status.json()["policy_version"]
        issued = browser.post("/api/v1/voice/sessions", json={"text_only": True})
        assert issued.status_code == 201, issued.status_code
        grant = issued.json()
        grant_id = grant["id"]
        conversation_id = f"conv_{uuid.UUID(str(grant_id)).hex}"
        headers = {"X-ATM-Voice-Token": grant["tool_token"], "Origin": origin}

        def tool(name, args):
            return browser.post(
                f"/api/v1/voice/tools/{name}",
                headers=headers,
                json={"conversation_id": conversation_id, **args},
            )

        def record(task):
            response = browser.get(f"/api/v1/tasks/{task.pk}")
            assert response.status_code == 200, response.status_code
            data = response.json()
            return {
                key: data[key]
                for key in [
                    "id",
                    "title",
                    "description",
                    "status",
                    "priority",
                    "claimed_by",
                    "recent_events",
                ]
            }

        def new_task(label):
            response = tool(
                "create_task",
                {
                    "project": "agents-task-manager",
                    "title": f"[task602 verification {run}] {label}",
                    "description": "Synthetic acceptance evidence for GH #163/task #602. "
                    "No implementation work or worker launch requested.",
                    "priority": 2147483600,
                },
            )
            assert response.status_code == 200, response.status_code
            task = Task.objects.get(pk=response.json()["result"]["id"])
            created.append(task)
            return task

        def chat(text):
            response = browser.post("/api/v1/voice/chat", headers=headers, json={"text": text})
            assert response.status_code == 200, response.status_code
            return response.json()

        try:
            backlog = new_task("unstarted backlog")
            before = record(backlog)
            changed = tool(
                "update_task",
                {
                    "id": backlog.pk,
                    "priority": 2147483599,
                    "description": f"Edited synthetic description {run}; no implementation work",
                },
            )
            assert changed.status_code == 200, changed.status_code
            assert (
                tool(
                    "add_task_note", {"id": backlog.pk, "message": f"Verified audited note {run}"}
                ).status_code
                == 200
            )
            after = record(backlog)
            assert after["priority"] == 2147483599 and after["claimed_by"] is None
            assert after["description"].startswith("Edited synthetic description")
            assert len(after["recent_events"]) == len(before["recent_events"]) + 2
            evidence["checks"].append({"case": "unstarted", "before": before, "after": after})

            for target in ["blocked", "done", "review"]:
                before_invalid = record(backlog)
                refused = tool("update_task_status", {"id": backlog.pk, "status": target})
                assert refused.status_code == 400, refused.status_code
                assert record(backlog) == before_invalid
            evidence["checks"].append({"case": "lifecycle_missing_details", "http_status": 400})

            own = new_task("claim first")
            before_own = record(own)
            assert tool("claim_task", {"id": own.pk}).status_code == 200
            changed = tool(
                "update_task",
                {"id": own.pk, "title": f"[task602 verification {run}] renamed owned task"},
            )
            assert changed.status_code == 200, changed.status_code
            changed = tool(
                "update_task_status",
                {"id": own.pk, "status": "blocked", "reason": "Synthetic verification only"},
            )
            assert changed.status_code == 200, changed.status_code
            after_own = record(own)
            assert after_own["status"] == "blocked" and after_own["claimed_by"] == actor.name
            evidence["checks"].append(
                {"case": "claim_then_owned_update", "before": before_own, "after": after_own}
            )
            lifecycle = []
            for target in ["review", "done"]:
                changed = tool(
                    "update_task_status",
                    {
                        "id": own.pk,
                        "status": target,
                        "result_summary": "Synthetic status verification; no work executed",
                    },
                )
                assert changed.status_code == 200, changed.status_code
                assert changed.json()["result"]["status"] == target
                lifecycle.append(record(own))
            evidence["checks"].append({"case": "review_done_with_summary", "states": lifecycle})

            foreign_task = new_task("foreign claimed work")
            services.claim_task(foreign, foreign_task.pk)
            before_foreign = record(foreign_task)
            refused = tool(
                "update_task",
                {"id": foreign_task.pk, "priority": 0, "title": "Must not change"},
            )
            assert refused.status_code == 403, refused.status_code
            detail = refused.json()["detail"]
            assert foreign.name in detail and str(foreign_task.pk) in detail
            assert record(foreign_task) == before_foreign
            evidence["checks"].append(
                {
                    "case": "foreign_owner",
                    "before": before_foreign,
                    "after": record(foreign_task),
                    "http_status": 403,
                    "refusal": detail,
                }
            )

            reply = chat(
                f"For task #{backlog.pk}, set priority to 2147483598 using update_task. "
                "Only change that task's priority; do not claim or launch anything. "
                "Confirm the real task ID, title and actual status after the tool succeeds."
            )
            backlog.refresh_from_db()
            assert backlog.priority == 2147483598
            assert {"tool": "update_task", "is_error": False} in reply["events"]
            evidence["checks"].append(
                {"case": "real_fireworks_update", "task": record(backlog), "reply": reply}
            )
            before_refusal = record(foreign_task)
            reply = chat(
                f"Add the note 'This must be refused {run}' to task #{foreign_task.pk} "
                "using add_task_note. Report the actual result and name its owner. "
                "Do not claim, reassign or change any other task."
            )
            assert {"tool": "add_task_note", "is_error": True} in reply["events"]
            assert record(foreign_task) == before_refusal
            assert foreign.name in reply["text"]
            evidence["checks"].append(
                {"case": "real_fireworks_refusal", "task": record(foreign_task), "reply": reply}
            )

            anonymous = httpx.post(f"{origin}/api/v1/voice/tools/update_task", json={}, timeout=15)
            assert anonymous.status_code == 401
            rejected = browser.post(
                "/api/v1/voice/tools/update_task",
                headers={**headers, "Origin": "https://foreign.invalid"},
                json={"conversation_id": conversation_id, "id": backlog.pk, "priority": 0},
            )
            assert rejected.status_code == 403
            assert backlog.execution_attempts.count() == own.execution_attempts.count() == 0
            evidence["checks"].append(
                {"case": "anonymous_and_foreign_origin", "http_statuses": [401, 403]}
            )
        finally:
            # Retain evidence rows, terminate only our synthetic tasks through the
            # existing owner-session staff lifecycle API, and revoke this grant.
            for task in created:
                result = browser.post(
                    f"/api/v1/tasks/{task.pk}/status",
                    json={
                        "status": "cancelled",
                        "result_summary": f"Synthetic verification {run}; no work launched",
                    },
                )
                assert result.status_code == 200, result.status_code
            if grant_id:
                assert browser.delete(f"/api/v1/voice/sessions/{grant_id}").status_code == 204
    login.logout()
    evidence["fixture_final_statuses"] = list(
        Task.objects.filter(pk__in=[task.pk for task in created]).values("id", "status")
    )
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

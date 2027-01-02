"""Stdio MCP tools backed by the authenticated coordinator REST API."""

import hashlib
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()
mcp = FastMCP("task-coordinator")


def error_messages(value) -> str:
    """Flatten a DRF error value, which nests lists and dicts per field."""
    if isinstance(value, list):
        return " ".join(error_messages(item) for item in value)
    if isinstance(value, dict):
        return " ".join(f"{name}: {error_messages(item)}" for name, item in sorted(value.items()))
    return str(value)


def error_detail(response) -> str:
    """Readable rejection text, including per-field validation errors (400s).

    Only the response body is used, so the agent's API key is never echoed back.
    """
    try:
        body = response.json()
    except ValueError:
        return "Request rejected"
    if isinstance(body, dict) and "detail" in body:
        body = body["detail"]
    return error_messages(body).strip()[:500] or "Request rejected"


def service() -> tuple[str, dict]:
    """The validated API root and this agent's headers."""
    base_url = os.environ.get("COORDINATOR_URL", "http://localhost:8000").rstrip("/")
    key = os.environ.get("COORDINATOR_API_KEY", "")
    parsed = urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("COORDINATOR_URL must be an absolute HTTP(S) service URL")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment or parsed.username:
        raise ValueError("COORDINATOR_URL must be the service origin, without /api or credentials")
    if not key:
        raise ValueError("Set COORDINATOR_API_KEY to this agent's API key")
    return f"{base_url}/api/", {"Authorization": f"Bearer {key}"}


def call(method: str, path: str, *, empty_claim_ok=False, timeout=15, **kwargs):
    root, headers = service()
    try:
        response = httpx.request(
            method, f"{root}{path.lstrip('/')}", headers=headers, timeout=timeout, **kwargs
        )
        if empty_claim_ok and response.status_code == 404:
            if response.json() == {"detail": "No ready tasks."}:
                return None
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = error_detail(exc.response)
        raise RuntimeError(f"Coordinator HTTP {exc.response.status_code}: {detail}") from None
    except httpx.RequestError:
        raise RuntimeError(
            "Coordinator request failed. Check service connectivity and task state before retrying."
        ) from None
    return response.json()


@mcp.tool()
def get_overview() -> list[dict]:
    """Summarize project status counts, active claims, blockers and dependency waiters."""
    return call("GET", "overview")


@mcp.tool()
def list_tasks(
    project: str | None = None,
    status: Literal["pending", "in_progress", "blocked", "review", "done", "cancelled", "removed"]
    | None = None,
    ready_only: bool = False,
    claimed_by: str | None = None,
    limit: int = 100,
    offset: int = 0,
    q: str | None = None,
    ordering: Literal[
        "priority",
        "-priority",
        "title",
        "-title",
        "project",
        "-project",
        "status",
        "-status",
        "claimed_by",
        "-claimed_by",
        "updated_at",
        "-updated_at",
    ] = "priority",
) -> dict:
    """List tasks with count and paginated items. Use offset for the next page.

    q searches title and description (up to 300 characters). A number or #123 also
    matches that ID. Use get_task for an exact ID lookup. Set claimed_by to
    "__unclaimed__" for unassigned tasks. Use ordering="-updated_at" for latest first.
    """
    params = {"limit": limit, "offset": offset}
    if project is not None:
        params["project"] = project
    if status is not None:
        params["status"] = status
    if claimed_by is not None:
        params["claimed_by"] = claimed_by
    if q is not None:
        params["q"] = q
    if ordering != "priority":
        params["ordering"] = ordering
    if ready_only:
        params["ready"] = "true"
    return call("GET", "tasks", params=params)


@mcp.tool()
def get_task(task_id: int) -> dict:
    """Get task details, prerequisites and the most recent twenty audit events."""
    return call("GET", f"tasks/{task_id}")


@mcp.tool()
def create_task(
    title: str,
    project: str,
    description: str = "",
    priority: int = 100,
    depends_on: list[int] | None = None,
    handoff_mode: Literal["off", "semi_auto"] = "off",
) -> dict:
    """Create a task with acceptance criteria and optional existing prerequisite IDs.

    handoff_mode "semi_auto" lets this task's sessions auto-approve binary
    approve/deny permission prompts unless a deny rule matches; questions and
    denied patterns still wait for a human. "off" is the default behaviour.
    """
    return call(
        "POST",
        "tasks",
        json={
            "title": title,
            "project": project,
            "description": description,
            "priority": priority,
            "depends_on": depends_on or [],
            "handoff_mode": handoff_mode,
        },
    )


@mcp.tool()
def update_task(
    task_id: int,
    title: str | None = None,
    description: str | None = None,
    project: str | None = None,
    priority: int | None = None,
    depends_on: list[int] | None = None,
    handoff_mode: Literal["off", "semi_auto"] | None = None,
) -> dict:
    """Edit your claimed task's editable fields; omitted arguments are left unchanged.

    Only the claiming agent may edit a task, so another agent's task is rejected
    with HTTP 403. Use claim_task first for ready unclaimed work and the lifecycle
    tools for status, blockers and summaries. This is the agent-Bearer path;
    the owner-only PM router's unstarted-task fast path is not a staff override
    available to MCP clients. Restart the MCP connection after updating this file
    to refresh tool discovery (deploying Django does not update local adapters).
    """
    changes = {
        "title": title,
        "description": description,
        "project": project,
        "priority": priority,
        "depends_on": depends_on,
        "handoff_mode": handoff_mode,
    }
    changes = {name: value for name, value in changes.items() if value is not None}
    if not changes:
        raise ValueError("Pass at least one field to update")
    return call("PATCH", f"tasks/{task_id}", json=changes)


@mcp.tool()
def list_pending_prompts() -> dict:
    """List unresolved permission and question prompts for your bound worker.

    Read-only: each card carries promptType (approve_deny, multiple_choice,
    free_text, unknown) alongside worker, session and request identity. Answering
    prompts stays with humans through the coordinator workspace.
    """
    return call("GET", "interactions")


@mcp.tool()
def claim_next_task(project: str | None = None) -> dict | None:
    """Atomically claim the highest-priority ready task; null means no ready task."""
    return call("POST", "tasks/next", json={"project": project}, empty_claim_ok=True)


@mcp.tool()
def claim_task(task_id: int) -> dict:
    """Claim a specific pending task only if all prerequisites are done and it is unclaimed."""
    return call("POST", f"tasks/{task_id}/claim", json={})


@mcp.tool()
def heartbeat(task_id: int) -> dict:
    """Renew your in-progress claim. Call every 2–5 minutes; claims expire after 15 minutes."""
    return call("POST", f"tasks/{task_id}/heartbeat", json={})


@mcp.tool()
def update_status(
    task_id: int,
    status: Literal["in_progress", "blocked", "review", "done", "cancelled"],
    reason: str = "",
    result_summary: str = "",
) -> dict:
    """Update your task. Blocked needs reason; review/done need summary. Resume via in_progress."""
    return call(
        "POST",
        f"tasks/{task_id}/status",
        json={
            "status": status,
            "reason": reason,
            "result_summary": result_summary,
        },
    )


@mcp.tool()
def release_task(task_id: int, reason: str = "") -> dict:
    """Return your task to pending and clear its claim. Include progress and remaining work."""
    return call("POST", f"tasks/{task_id}/release", json={"reason": reason})


@mcp.tool()
def add_note(task_id: int, message: str) -> dict:
    """Append a durable note. A task claimed by another agent cannot be annotated."""
    return call("POST", f"tasks/{task_id}/notes", json={"message": message})


@mcp.tool()
def list_pipes(project: str, limit: int = 20, offset: int = 0) -> dict:
    """List a project's pipes newest first, with stages, workers, models, status and artifacts.

    Read-only: pipe create/approve/stop remain staff-session-only because they
    control worker execution and agent keys hold no owner/CSRF queue capability.
    """
    return call(
        "GET",
        f"projects/{project}/pipes",
        params={"limit": limit, "offset": offset},
    )


@mcp.tool()
def get_pipe(project: str, pipe_id: int) -> dict:
    """Read one pipe on a project: ordered stages, status, artifacts and latest jobs.

    Read-only. A pipe from another project is rejected with HTTP 404.
    """
    return call("GET", f"projects/{project}/pipes/{pipe_id}")


@mcp.tool()
def list_chat_rooms(project: str | None = None, status: str | None = None) -> dict:
    """List multi-AI chat rooms with their status, turn and message counts.

    Read-only: posting into a room spends model budget and an acting
    participant mutates with its owner's authority, so room writes stay
    staff-session-only, as pipe create/approve/stop do.
    """
    params = {}
    if project is not None:
        params["project"] = project
    if status is not None:
        params["status"] = status
    return call("GET", "chat/rooms", params=params)


@mcp.tool()
def get_chat_room(room_id: int) -> dict:
    """Read one chat room: its topic, participants, roles, models and turn state."""
    return call("GET", f"chat/rooms/{room_id}")


@mcp.tool()
def read_chat_messages(
    room_id: int,
    limit: int = 20,
    before: int | None = None,
    after: int | None = None,
) -> dict:
    """Read a page of a room's transcript. Newest page by default.

    Pass `before` for an older page or `after` for a newer one, using the
    cursors a previous page returned; the two cannot be combined.
    """
    params = {"limit": limit}
    if after is not None:
        params["after"] = after
    elif before is not None:
        params["before"] = before
    else:
        params["latest"] = "true"
    return call("GET", f"chat/rooms/{room_id}/messages", params=params)


@mcp.tool()
def list_documents(
    project: str | None = None, search: str | None = None, limit: int = 50, offset: int = 0
) -> dict:
    """List project documents (specs, guides, notes, PDFs) with their ids and versions.

    `search` matches titles, file names and descriptions. Read one with
    read_document, or save the original file with download_document.
    """
    params = {"limit": limit, "offset": offset}
    if project is not None:
        params["project"] = project
    if search is not None:
        params["q"] = search
    return call("GET", "documents", params=params)


@mcp.tool()
def read_document(
    document_id: int, version: int | None = None, offset: int = 0, limit: int = 40000
) -> dict:
    """Read a text document (Markdown, text, JSON, CSV...). Newest version by default.

    Long documents come in parts: call again with `offset` set to next_offset until
    it is null. PDFs, images and other formats answer HTTP 415: use download_document.
    HTTP 503 means the document storage is off; continue without documents.
    """
    params = {"offset": offset, "limit": limit}
    if version is not None:
        params["version"] = version
    return call("GET", f"documents/{document_id}/text", params=params, timeout=40)


@mcp.tool()
def download_document(document_id: int, destination: str, version: int | None = None) -> dict:
    """Save a document's original file on this machine, for PDFs, images and Office files.

    `destination` is a new file path, or an existing folder to use the document's own
    name. Existing files are never overwritten.
    """
    document = call("GET", f"documents/{document_id}")
    target = Path(destination).expanduser()
    if target.is_dir():
        target = target / Path(document["filename"]).name
    if target.exists():
        raise ValueError(f"{target} already exists; choose another destination")
    if not target.parent.is_dir():
        raise ValueError(f"The folder {target.parent} does not exist")
    wanted = version or document["current"]["number"]
    root, headers = service()
    digest, size = hashlib.sha256(), 0
    partial = target.with_name(f".{target.name}.partial")
    try:
        with httpx.stream(
            "GET",
            f"{root}documents/{document_id}/file",
            params={"version": wanted},
            headers=headers,
            timeout=60,
        ) as response:
            if response.is_error:
                response.read()
                raise RuntimeError(
                    f"Coordinator HTTP {response.status_code}: {error_detail(response)}"
                )
            with partial.open("xb") as output:
                for block in response.iter_bytes():
                    digest.update(block)
                    size += len(block)
                    output.write(block)
            if digest.hexdigest() != response.headers.get("X-Document-SHA256"):
                raise RuntimeError("The download was incomplete. Try again.")
        # A hard link fails if the name appeared meanwhile, unlike a rename.
        os.link(partial, target)
    except httpx.RequestError:
        raise RuntimeError("The download was interrupted. Try again.") from None
    finally:
        partial.unlink(missing_ok=True)
    return {"path": str(target), "bytes": size, "version": wanted}


def document_file(path: str | None, text: str | None, filename: str | None = None) -> dict:
    """Request arguments for a new file, from this machine or from written text."""
    if (path is None) == (text is None):
        raise ValueError("Pass either path or text")
    if text is not None:
        return {"json": {"text": text, **({"filename": filename} if filename else {})}}
    source = Path(path).expanduser()
    if not source.is_file():
        raise ValueError(f"{source} is not a file")
    return {"files": {"file": (filename or source.name, source.read_bytes())}}


@mcp.tool()
def create_document(
    project: str,
    title: str,
    path: str | None = None,
    text: str | None = None,
    filename: str | None = None,
    description: str = "",
) -> dict:
    """Add a document to a project, from a file on this machine or from text.

    With `text`, `filename` is required (for example decisions.md). A name already
    used in the project answers HTTP 409: use save_document_version instead.
    Never store passwords, keys or tokens in documents.
    """
    request = document_file(path, text, filename)
    fields = {"project": project, "title": title, "description": description}
    if "json" in request:
        request["json"].update(fields)
    else:
        request["data"] = fields
    return call("POST", "documents", timeout=60, **request)


@mcp.tool()
def save_document_version(
    document_id: int, base_version: int, path: str | None = None, text: str | None = None
) -> dict:
    """Save a new version of a document; earlier versions are kept.

    `base_version` is the version you read. If someone saved a newer one, this answers
    HTTP 409: read it and merge before trying again.
    """
    request = document_file(path, text)
    if "json" in request:
        request["json"]["base_version"] = base_version
    else:
        request["data"] = {"base_version": str(base_version)}
    return call("POST", f"documents/{document_id}/versions", timeout=60, **request)


@mcp.tool()
def report_planning_job(
    job_id: int,
    token: str,
    status: Literal["heartbeat", "done", "blocked", "review"],
    summary: str = "",
) -> dict:
    """Report a planning job using its first-prompt capability. Done requires verified results.

    Use heartbeat every 2–5 minutes. The token permits reporting only this job,
    even when the local MCP agent differs from the worker's task owner.
    After a timeout, a report can restore this running job's claim if the task
    remains ready and unassigned. On an ownership conflict, check Planning.
    """
    return call(
        "POST",
        f"planning/jobs/{job_id}/report",
        json={
            "token": token,
            "status": status,
            "summary": summary,
        },
    )


if __name__ == "__main__":
    mcp.run()

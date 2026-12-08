"""Task #513: verify rendered task details with isolated API fixtures.

Build the frontend, then run with a Python environment containing Playwright.
--url can check published assets; all API and WebSocket traffic is intercepted,
so no login, application data or remote writes are involved.
"""

import argparse
import functools
import http.server
import json
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright
from verify_handoff_mode_browser import QuietHandler, task_body


def readable(locator):
    """Visibility alone passes for transparent or background-colored text."""
    expect(locator).to_be_visible()
    dialog = locator.locator("xpath=ancestor::*[@role='dialog']")
    try:
        expect(dialog).to_have_css("opacity", "1")
    except AssertionError:
        print(
            dialog.evaluate("""element => ({
          inline: element.getAttribute('style'),
          animation: getComputedStyle(element).animation,
          animations: element.getAnimations().map(a => ({
            state: a.playState, time: a.currentTime, frames: a.effect.getKeyframes()
          })),
          rules: [...document.styleSheets].flatMap(sheet => {
            try { return [...sheet.cssRules].filter(rule =>
              rule.selectorText?.includes('task-modal') || rule.name === 'modal-in'
            ).map(rule => rule.cssText); } catch { return []; }
          })
        })""")
        )
        raise
    result = locator.evaluate("""element => {
      const style = getComputedStyle(element);
      let opacity = 1;
      for (let node = element; node; node = node.parentElement)
        opacity *= Number(getComputedStyle(node).opacity);
      return {color: style.color, opacity, size: parseFloat(style.fontSize),
        background: getComputedStyle(element.closest('[role="dialog"]')).backgroundColor};
    }""")
    assert result["opacity"] > 0.9, result
    assert result["size"] >= 10, result
    assert result["color"] != result["background"], result
    assert result["color"] not in ("transparent", "rgba(0, 0, 0, 0)"), result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Optional published SPA origin; APIs are mocked")
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "frontend/dist"
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(root))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = args.url or f"http://127.0.0.1:{server.server_port}"
    task = task_body(dict(status="in_progress", mode="off"))
    task.update(
        title="Task details regression #513",
        description="## Drawer acceptance\n\nVisible description and **formatted criteria**.\n\n"
        + "\n\n".join(f"Paragraph {index}: inspect the task." for index in range(45))
        + "\n\nEnd of description.",
    )
    task_id = task["id"]
    state = dict(error=False)
    writes, errors, checks = [], [], []
    statuses = ["pending", "in_progress", "blocked", "review", "done", "cancelled"]

    def api(route):
        request = route.request
        path = urlsplit(request.url).path
        query = parse_qs(urlsplit(request.url).query)
        if request.method != "GET":
            writes.append(path)
            route.fulfill(status=405, json={"detail": "Read-only test fixture"})
            return
        if path.endswith("/auth/me"):
            body = dict(id=1, username="fixture-owner", role="owner", email="")
        elif path.endswith("/meta"):
            body = dict(statuses=statuses, priorities=[])
        elif path.endswith("/dashboard/workspace"):
            body = dict(
                server_time=task["updated_at"],
                projects=[dict(slug="alpha", name="Alpha", kind="code", active_count=1)],
                agents=[],
                events=[],
                total=1,
                counts={status: int(status == task["status"]) for status in statuses},
                ready_count=0,
            )
        elif path.endswith(f"/tasks/{task_id}/events"):
            body = dict(
                items=[
                    dict(
                        id=index,
                        task=task_id,
                        event_type="note",
                        agent="fixture-agent",
                        message=f"Audit note {index}: visible task history",
                        created_at=task["updated_at"],
                    )
                    for index in range(30, 0, -1)
                ],
                next_before=None,
            )
        elif path.endswith(f"/tasks/{task_id}"):
            if state["error"]:
                route.fulfill(status=503, json={"detail": "Task detail temporarily unavailable"})
                return
            body = task
        elif path.endswith("/tasks"):
            match = not query.get("status") or query["status"][0] == task["status"]
            body = dict(count=int(match), items=[task] if match else [])
        else:
            body = dict(count=0, items=[])
        route.fulfill(json=body)

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for theme in ("dark", "light"):
                for width, height in ((1440, 900), (2040, 1200), (390, 844)):
                    context = browser.new_context(viewport=dict(width=width, height=height))
                    context.add_init_script(
                        f"localStorage.setItem('agent-ops-theme', {json.dumps(theme)})"
                    )
                    context.route("**/api/**", api)
                    context.route_web_socket("**/ws/**", lambda socket: None)
                    page = context.new_page()
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    for view in ("list", "kanban"):
                        page.goto(f"{origin}/?view={view}")
                        if view == "kanban" and width == 390:
                            page.get_by_label("Board column").select_option("in_progress")
                        trigger = page.get_by_role("button", name=f"Open task: {task['title']}")
                        trigger.click()
                        dialog = page.get_by_role("dialog")
                        readable(dialog.get_by_role("heading", name=task["title"], exact=True))
                        readable(dialog.get_by_text("Assigned agent", exact=True))
                        readable(dialog.get_by_text("alpha", exact=True).last)
                        readable(dialog.get_by_text("formatted criteria", exact=True))
                        expect(dialog.get_by_text("In progress", exact=True)).to_be_visible()
                        body = dialog.locator(".modal-body")
                        body.hover()
                        page.mouse.wheel(0, 10000)
                        expect(
                            dialog.get_by_text("End of description.", exact=True)
                        ).to_be_in_viewport()
                        page.wait_for_function(
                            "document.querySelector('.modal-body').scrollTop > 0"
                        )
                        dialog.get_by_role("tab", name="Activity", exact=True).click()
                        first_note = dialog.get_by_text(
                            "Audit note 30: visible task history", exact=True
                        )
                        first_note.scroll_into_view_if_needed()
                        readable(first_note)
                        body.hover()
                        page.mouse.wheel(0, 10000)
                        expect(
                            dialog.get_by_text("Audit note 1: visible task history", exact=True)
                        ).to_be_in_viewport()
                        dialog.get_by_role("tab", name="Overview", exact=True).click()
                        if args.screenshot and view == "list":
                            path = args.screenshot.with_name(
                                f"{args.screenshot.stem}-{theme}-{width}{args.screenshot.suffix}"
                            )
                            dialog.locator(".modal-body").evaluate("el => el.scrollTop = 0")
                            page.screenshot(path=str(path))
                        if view == "list":
                            page.keyboard.press("Escape")
                        else:
                            dialog.get_by_role("button", name="Close task details").click()
                        expect(dialog).not_to_be_visible()
                        expect(trigger).to_be_focused()
                        page.wait_for_function("!new URLSearchParams(location.search).has('task')")
                        checks.append(f"{theme}/{width}/{view}")
                    context.close()
            # A failed request must still show a readable, closable error and Retry.
            context = browser.new_context()
            context.route("**/api/**", api)
            context.route_web_socket("**/ws/**", lambda socket: None)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            state["error"] = True
            page.goto(f"{origin}/?task={task_id}")
            dialog = page.get_by_role("dialog")
            readable(dialog.get_by_text("Task detail temporarily unavailable", exact=True))
            state["error"] = False
            dialog.get_by_role("button", name="Try again").click()
            readable(dialog.get_by_role("heading", name=task["title"], exact=True))
            assert not errors, errors
            assert not writes, writes
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print(json.dumps(dict(checks=checks, error_retry="passed", page_errors=errors, writes=writes)))


if __name__ == "__main__":
    main()

"""Built dashboard: project documents against the real API and an S3 server.

Run with `uv run --with playwright python scripts/verify_documents_browser.py` after
`npm run build --prefix frontend`. Uses a temporary database and an in-process S3
server that is stopped half way, as when the host that stores the files is off.
"""

import http.client
import http.server
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from moto.server import ThreadedMotoServer
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend/dist"
SEED = """
import json
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore
from accounts.services import set_role
from coordinator import document_store
from coordinator.models import Project
document_store.client().create_bucket(Bucket="browser-documents")
for slug, name in (("alpha", "Alpha"), ("beta", "Beta")):
    Project.objects.create(slug=slug, name=name)
sessions = {}
for role in ("member", "viewer"):
    user = get_user_model().objects.create_user(role + "-user")
    set_role(user, role, actor="browser check")
    session = SessionStore()
    session[SESSION_KEY] = str(user.pk)
    session[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
    session[HASH_SESSION_KEY] = user.get_session_auth_hash()
    session.save()
    sessions[role] = session.session_key
print("SESSIONS " + json.dumps(sessions))
"""


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def front_door(api_port):
    """The SPA and the API on one origin, like the Caddy front door."""

    class Handler(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def __init__(self, *args):
            super().__init__(*args, directory=str(DIST))

        def log_message(self, *args):
            pass

        def proxy(self):
            length = int(self.headers.get("Content-Length") or 0)
            upstream = http.client.HTTPConnection("127.0.0.1", api_port, timeout=30)
            upstream.request(self.command, self.path, self.rfile.read(length), dict(self.headers))
            response = upstream.getresponse()
            body = response.read()
            self.send_response(response.status)
            for name, value in response.getheaders():
                if name.lower() not in {"connection", "transfer-encoding", "content-length"}:
                    self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.proxy() if self.path.startswith("/api/") else super().do_GET()

        do_POST = do_PATCH = do_DELETE = proxy

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def wait_ready(url):
    for _ in range(100):
        try:
            urllib.request.urlopen(url, timeout=1)
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("The API did not start")


def main():
    expect.set_options(timeout=15_000)
    evidence = Path(os.environ.get("DOCUMENTS_EVIDENCE", tempfile.gettempdir()))
    storage = ThreadedMotoServer(ip_address="127.0.0.1", port=free_port(), verbose=False)
    storage.start()
    host, port = storage.get_host_and_port()
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        env = {
            **os.environ,
            "DATABASE_URL": f"sqlite:///{folder / 'check.sqlite3'}",
            "REDIS_URL": "",
            "DJANGO_DEBUG": "true",
            "DOCUMENT_S3_ENDPOINT": f"http://{host}:{port}",
            "DOCUMENT_S3_BUCKET": "browser-documents",
            "DOCUMENT_S3_ACCESS_KEY": "test",
            "DOCUMENT_S3_SECRET_KEY": "test-secret",
        }

        def manage(*args):
            return subprocess.run(
                [sys.executable, "manage.py", *args],
                cwd=ROOT,
                env=env,
                check=True,
                capture_output=True,
                text=True,
            ).stdout

        manage("migrate", "--noinput")
        seeded = manage("shell", "-c", SEED)
        sessions = json.loads(seeded.split("SESSIONS ", 1)[1].splitlines()[0])
        api_port = free_port()
        api = subprocess.Popen(
            [
                *(sys.executable, "-m", "uvicorn", "config.asgi:application"),
                *("--port", str(api_port), "--log-level", "error"),
            ],
            cwd=ROOT,
            env=env,
        )
        try:
            wait_ready(f"http://127.0.0.1:{api_port}/healthz")
            check(front_door(api_port), sessions, storage, folder, evidence)
        finally:
            api.terminate()
            api.wait(timeout=10)
    print("Documents verified in the built dashboard")


def check(origin, sessions, storage, folder, evidence):
    guide = folder / "guide.md"
    guide.write_text(
        "# Release guide\n\n- Build\n- Test\n\n| Step | Owner |\n|---|---|\n| Ship | CI |\n\n"
        "<script>window.documentRan = true</script>\n\n![logo](https://tracker.invalid/x.png)\n"
    )
    second = folder / "guide-2.md"
    second.write_text("# Release guide\n\nSecond edition\n")
    image = folder / "diagram.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 40)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        def visit(role, **options):
            context = browser.new_context(accept_downloads=True, **options)
            context.add_cookies([dict(name="sessionid", value=sessions[role], url=origin)])
            # The sign-in form sets this cookie; the seeded session skips that form.
            context.request.get(f"{origin}/api/v1/auth/csrf")
            page = context.new_page()
            page.outside = []
            page.problems = []
            page.on(
                "request",
                lambda request: (
                    request.url.startswith(("http://", "https://"))
                    and not request.url.startswith(origin)
                    and page.outside.append(request.url)
                ),
            )
            page.on("pageerror", lambda error: page.problems.append(str(error)))
            page.route_web_socket("**/ws/dashboard/", lambda socket: None)
            page.goto(f"{origin}/?section=documents")
            return page

        page = visit("member", viewport=dict(width=1280, height=850))
        view = page.locator(".doc-workspace")
        expect(view).to_contain_text("No documents yet")

        # 1. Upload, then read the rendered Markdown.
        view.get_by_role("button", name="Add document").click()
        view.locator("input[name=file]").set_input_files(guide)
        view.locator("select[name=project]").select_option("alpha")
        view.locator("input[name=title]").fill("Release guide")
        view.locator("textarea[name=description]").fill("How we ship")
        view.get_by_role("button", name="Upload", exact=True).click()
        preview = view.locator(".doc-preview")
        expect(preview.locator("h1")).to_have_text("Release guide")
        expect(preview.locator("td").first).to_have_text("Ship")
        assert page.evaluate("window.documentRan === undefined")
        assert page.outside == [], page.outside
        page.screenshot(path=str(evidence / "documents-detail.png"))

        # 2. A new version keeps the first one readable.
        view.get_by_label("New version file").set_input_files(second)
        expect(preview).to_contain_text("Second edition")
        view.locator(".doc-version select").select_option("1")
        expect(preview.locator("td").first).to_have_text("Ship")

        # 3. Edit details and download the exact file.
        view.get_by_role("button", name="Edit details").click()
        view.locator("input[name=title]").fill("Shipping guide")
        view.get_by_role("button", name="Save").click()
        expect(view.locator("h2")).to_have_text("Shipping guide")
        with page.expect_download() as download:
            view.get_by_role("link", name="Download").click()
        assert Path(download.value.path()).read_bytes() == guide.read_bytes()
        assert download.value.suggested_filename == "guide.md"

        # 4. Files without a preview, and a repeated name is refused.
        def add(path, project):
            view.get_by_role("button", name="Add document").click()
            view.locator("input[name=file]").set_input_files(path)
            view.locator("select[name=project]").select_option(project)
            view.get_by_role("button", name="Upload", exact=True).click()

        view.get_by_role("button", name="All documents").click()
        add(image, "beta")
        expect(preview).to_contain_text("No preview for this file")
        view.get_by_role("button", name="All documents").click()
        add(guide, "alpha")
        expect(view.get_by_role("alert")).to_contain_text("already has a document named guide.md")
        view.get_by_role("button", name="Close").click()

        # A stored PDF opens in the page, and a broken one says so.
        printer = browser.new_page()
        printer.set_content('<h1 style="break-after:page">Chapter one</h1><h1>Chapter two</h1>')
        manual, broken = folder / "manual.pdf", folder / "broken.pdf"
        manual.write_bytes(printer.pdf())
        broken.write_bytes(b"not a pdf")
        printer.close()
        for path in (manual, broken):
            add(path, "beta")
            if path is manual:
                expect(preview.locator(".docs-text")).to_contain_text("Chapter one")
                page.screenshot(path=str(evidence / "documents-pdf.png"))
                preview.get_by_role("button", name="Next PDF page").click()
                expect(preview.locator(".docs-text")).to_contain_text("Chapter two")
            else:
                expect(preview.get_by_role("alert")).to_contain_text("can’t be shown here")
            view.get_by_role("button", name="Remove").click()
            view.locator(".doc-confirm").get_by_role("button", name="Remove").click()

        # 5. Search and project filter.
        rows = view.locator(".doc-list li")
        expect(rows).to_have_count(2)
        page.screenshot(path=str(evidence / "documents-list.png"))
        view.get_by_label("Search documents").fill("ship")
        expect(rows).to_have_count(1)
        view.get_by_label("Search documents").fill("")
        view.get_by_label("Project", exact=True).select_option("beta")
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("diagram.png")
        view.get_by_label("Project", exact=True).select_option("")
        expect(rows).to_have_count(2)

        # 6. Viewers read and download only.
        reader = visit("viewer", viewport=dict(width=390, height=780), color_scheme="light")
        read = reader.locator(".doc-workspace")
        expect(read.locator(".doc-list li")).to_have_count(2)
        expect(read.get_by_role("button", name="Add document")).to_have_count(0)
        assert reader.evaluate(
            "document.querySelector('.doc-workspace').scrollWidth <= "
            "document.querySelector('.doc-workspace').clientWidth"
        )
        reader.screenshot(path=str(evidence / "documents-phone.png"))
        read.locator(".doc-list li", has_text="Shipping guide").click()
        expect(read.get_by_role("link", name="Download")).to_be_visible()
        expect(read.get_by_role("button", name="Remove")).to_have_count(0)

        # 7. The storage host goes off: the list and the rest of the app still work.
        storage.stop()
        time.sleep(11)  # the last good answer is remembered for ten seconds
        page.reload()
        expect(view.locator(".doc-offline")).to_contain_text("Document storage is offline")
        expect(rows).to_have_count(2)
        page.screenshot(path=str(evidence / "documents-offline.png"))
        rows.filter(has_text="Shipping guide").click()
        expect(preview).to_contain_text("can’t be opened right now")
        expect(view.get_by_role("button", name="Download")).to_be_disabled()
        expect(view.get_by_role("button", name="Upload new version")).to_be_disabled()
        page.locator(".sidebar").get_by_role("button", name="All tasks").click()
        expect(page.locator(".workspace-heading")).to_be_visible()
        page.locator(".sidebar").get_by_role("button", name="Documents").click()

        # 8. It comes back without a reload; removing asks first.
        storage.start()
        expect(view.locator(".doc-offline")).to_have_count(0, timeout=40_000)
        rows.filter(has_text="diagram.png").click()
        view.get_by_role("button", name="Remove").click()
        view.get_by_role("button", name="Keep").click()
        view.get_by_role("button", name="Remove").click()
        view.locator(".doc-confirm").get_by_role("button", name="Remove").click()
        expect(rows).to_have_count(1)
        assert page.problems == [] and reader.problems == [], (page.problems, reader.problems)
        browser.close()


if __name__ == "__main__":
    main()

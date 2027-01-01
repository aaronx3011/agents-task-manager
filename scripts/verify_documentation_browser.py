"""Run after the frontend build. Test the PDF reader without external services."""

import functools
import http.server
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def main():
    root = Path(__file__).resolve().parents[1] / "frontend/dist"
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    with (
        http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
        sync_playwright() as pw,
    ):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}"
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content('<h1 style="break-after:page">First chapter</h1><h1>Second chapter</h1>')
        pdf = page.pdf()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def api(route):
            path = urlsplit(route.request.url).path.replace("/api/v1/", "/api/")
            if path == "/api/auth/me":
                body = dict(id=1, username="reader", role="viewer", email="")
            elif path == "/api/dashboard/workspace":
                body = dict(
                    projects=[
                        dict(slug="guide", name="Guide", docs_path=origin + "/guide.PDF?v=2"),
                        dict(slug="unsafe", name="Unsafe", docs_path="javascript:alert(1)"),
                    ],
                    agents=[],
                    events=[],
                    counts={},
                    total=0,
                )
            else:
                body = dict(count=0, items=[])
            route.fulfill(json=body)

        page.route("**/api/**", api)
        page.route(
            "**/guide.PDF*", lambda route: route.fulfill(body=pdf, content_type="application/pdf")
        )
        page.route_web_socket("**/ws/dashboard/", lambda ws: ws.send('{"type":"connected"}'))
        page.goto(origin)

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        button("Documentation").click()
        expect(page.get_by_role("link", name="Setup guide")).to_be_visible()
        expect(page.locator('a[href^="javascript:"]')).to_have_count(0)
        button("View PDF").click()
        text = page.locator(".docs-text")
        expect(text).to_contain_text("First chapter")
        expect(button("Previous PDF page")).to_be_disabled()
        button("Next PDF page").click()
        expect(text).to_contain_text("Second chapter")
        expect(button("Next PDF page")).to_be_disabled()
        canvas = page.locator(".docs-sheet canvas")
        width = canvas.bounding_box()["width"]
        button("Zoom in").click()
        expect(text).to_contain_text("Second chapter")
        assert canvas.bounding_box()["width"] > width
        button("Fit width").click()
        button("Close PDF").click()
        page.route("**/guide.PDF*", lambda route: route.fulfill(status=403, body="Denied"))
        button("View PDF").click()
        expect(page.get_by_role("alert")).to_contain_text("Preview unavailable")
        expect(page.get_by_role("link", name="Open original")).to_have_attribute(
            "href", origin + "/guide.PDF?v=2"
        )
        button("Close PDF").click()
        page.set_viewport_size({"width": 390, "height": 844})
        page.reload()
        expect(button("Documentation")).to_have_attribute("aria-pressed", "true")
        picker = page.get_by_label("Choose PDF")
        picker.set_input_files(dict(name="local.pdf", mimeType="application/pdf", buffer=pdf))
        expect(text).to_contain_text("First chapter")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        button("Next PDF page").click()
        expect(text).to_contain_text("Second chapter")
        picker.set_input_files(dict(name="bad.pdf", mimeType="application/pdf", buffer=b"broken"))
        expect(page.get_by_role("alert")).to_contain_text("valid PDF")
        button("Close PDF").click()
        assert not errors, errors
        browser.close()
        server.shutdown()
        print("PASS project PDF, local file, navigation, zoom, mobile and invalid file")


if __name__ == "__main__":
    main()

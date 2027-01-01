"""Project documents: names in the database, files in an S3-compatible bucket."""

import hashlib
import socket
import time

import httpx
import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from moto.server import ThreadedMotoServer

import mcp_server as tools
from accounts.models import Role
from accounts.services import set_role
from coordinator import document_store as store
from coordinator import documents
from coordinator.models import DocumentVersion, Project, ProjectDocument

BUCKET = "test-documents"


@pytest.fixture(scope="module")
def s3_server():
    server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
    server.start()
    host, port = server.get_host_and_port()
    yield f"http://{host}:{port}"
    server.stop()


@pytest.fixture
def bucket(settings, s3_server):
    settings.DOCUMENT_S3_ENDPOINT = s3_server
    settings.DOCUMENT_S3_BUCKET = BUCKET
    settings.DOCUMENT_S3_ACCESS_KEY = "test"
    settings.DOCUMENT_S3_SECRET_KEY = "test-secret"
    cache.delete(store.STATUS_KEY)
    s3 = store.client()
    s3.create_bucket(Bucket=BUCKET)
    yield s3
    for item in s3.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        s3.delete_object(Bucket=BUCKET, Key=item["Key"])
    s3.delete_bucket(Bucket=BUCKET)
    cache.delete(store.STATUS_KEY)


@pytest.fixture
def offline(settings):
    """Point at a port nothing listens on, as when the bucket's host is off."""

    def switch_off():
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        settings.DOCUMENT_S3_ENDPOINT = f"http://127.0.0.1:{port}"
        settings.DOCUMENT_S3_ACCESS_KEY = "test"
        settings.DOCUMENT_S3_SECRET_KEY = "test-secret"
        cache.delete(store.STATUS_KEY)

    yield switch_off
    cache.delete(store.STATUS_KEY)


@pytest.fixture
def member(django_user_model, db):
    user = django_user_model.objects.create_user("maria")
    set_role(user, Role.MEMBER, actor="test")
    client = Client()
    client.force_login(user)
    return client


def keys(s3):
    return [item["Key"] for item in s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])]


def upload(client, name="guide.md", content=b"# Guide\n", **fields):
    return client.post(
        "/api/v1/documents",
        {"project": "coordinator", "file": SimpleUploadedFile(name, content), **fields},
    )


def body(response):
    return response.content


def test_upload_and_download_round_trip(bucket, member, project):
    content = bytes(range(256)) * 5000
    response = upload(member, "plan.pdf", content, title="Launch plan", description="Q1")
    assert response.status_code == 201, response.content
    created = response.json()
    assert created["project"] == "coordinator"
    assert created["title"] == "Launch plan"
    assert created["current"]["number"] == 1
    assert created["current"]["size"] == len(content)
    assert created["current"]["sha256"] == hashlib.sha256(content).hexdigest()
    assert created["current"]["content_type"] == "application/pdf"
    assert "maria" in created["updated_by"]
    assert "storage_key" not in response.content.decode()

    download = member.get(f"/api/v1/documents/{created['id']}/file")
    assert download.status_code == 200
    assert body(download) == content


def test_downloads_never_run_on_this_origin(bucket, member, project):
    page = b"<script>alert(1)</script>"
    pk = upload(member, "résumé 1.html", page).json()["id"]
    download = member.get(f"/api/v1/documents/{pk}/file")
    assert (
        download["Content-Disposition"] == "attachment; filename*=UTF-8''r%C3%A9sum%C3%A9%201.html"
    )
    assert "sandbox" in download["Content-Security-Policy"]
    assert download["X-Content-Type-Options"] == "nosniff"
    assert body(download) == page


def test_empty_file_is_kept(bucket, member, project):
    pk = upload(member, "empty.txt", b"").json()["id"]
    assert body(member.get(f"/api/v1/documents/{pk}/file")) == b""
    assert member.get(f"/api/v1/documents/{pk}/text").json()["text"] == ""


def test_agent_writes_text_and_reads_it_in_parts(bucket, api_client, project):
    text = "ñandú " * 1000
    response = api_client.post(
        "/api/v1/documents",
        {"project": "coordinator", "filename": "notes.md", "text": text},
        content_type="application/json",
    )
    assert response.status_code == 201, response.content
    created = response.json()
    assert created["title"] == "notes.md"
    assert created["updated_by"] == "agent:alpha"
    parts, offset = [], 0
    while offset is not None:
        page = api_client.get(f"/api/v1/documents/{created['id']}/text?offset={offset}&limit=2500")
        parts.append(page.json()["text"])
        offset = page.json()["next_offset"]
    assert len(parts) == 3
    assert "".join(parts) == text


def test_binary_document_is_not_readable_as_text(bucket, member, project):
    pk = upload(member, "photo.png", b"\x89PNG\x00\xff").json()["id"]
    response = member.get(f"/api/v1/documents/{pk}/text")
    assert response.status_code == 415
    assert "Download" in response.json()["detail"]


def test_versions_are_kept_and_stale_edits_refused(bucket, member, api_client, project):
    pk = upload(member, content=b"one").json()["id"]
    path = f"/api/v1/documents/{pk}"

    def save(text, base):
        return api_client.post(
            f"{path}/versions", {"text": text, "base_version": base}, "application/json"
        )

    second = save("two", 1)
    assert second.status_code == 201
    assert [item["number"] for item in second.json()["versions"]] == [2, 1]
    stale = save("lost", 1)
    assert stale.status_code == 409
    assert "Version 2" in stale.json()["detail"]
    assert member.get(f"{path}/text").json()["text"] == "two"
    assert member.get(f"{path}/text?version=1").json()["text"] == "one"
    assert member.get(f"{path}/text?version=9").status_code == 404
    # The refused file does not stay behind in the bucket.
    assert len(keys(bucket)) == 2


def test_file_names_are_unique_per_project_until_archived(bucket, member, project):
    Project.objects.create(slug="other", name="Other")
    pk = upload(member).json()["id"]
    assert upload(member).status_code == 409
    assert upload(member, project="other").status_code == 201
    assert len(keys(bucket)) == 2
    assert member.delete(f"/api/v1/documents/{pk}").status_code == 204
    assert member.get(f"/api/v1/documents/{pk}").status_code == 404
    assert upload(member).status_code == 201
    # Removing hides the document; its file stays recoverable.
    assert len(keys(bucket)) == 3
    archived = ProjectDocument.objects.get(pk=pk)
    assert archived.archived_at and "maria" in archived.archived_by


def test_a_name_taken_during_the_upload_leaves_no_file_behind(bucket, member, project, monkeypatch):
    real = documents.upload

    def slow_upload(target, filename, data):
        stored = real(target, filename, data)
        ProjectDocument.objects.create(project=target, filename=filename, title="First")
        return stored

    monkeypatch.setattr(documents, "upload", slow_upload)
    assert upload(member).status_code == 409
    assert keys(bucket) == []


@pytest.mark.parametrize(
    ("name", "saved"), [("../../etc/passwd", "passwd"), ("C:\\docs\\spec.md", "spec.md")]
)
def test_paths_are_reduced_to_file_names(bucket, api_client, project, name, saved):
    response = api_client.post(
        "/api/v1/documents",
        {"project": "coordinator", "filename": name, "text": "x"},
        content_type="application/json",
    )
    assert response.json()["filename"] == saved


@pytest.mark.parametrize(
    "body_",
    [
        {"project": "coordinator", "text": "no name"},
        {"project": "coordinator", "filename": "a\nb.md", "text": "x"},
        {"project": "coordinator", "filename": "..", "text": "x"},
        {"project": "coordinator", "filename": "x.md"},
        {"filename": "x.md", "text": "x"},
    ],
)
def test_invalid_documents_are_refused(bucket, api_client, project, body_):
    response = api_client.post("/api/v1/documents", body_, content_type="application/json")
    assert response.status_code == 400
    assert keys(bucket) == [] and not ProjectDocument.objects.exists()


def test_unknown_project_and_size_limit(bucket, member, project, settings):
    assert upload(member, project="missing").status_code == 404
    settings.DOCUMENT_MAX_BYTES = 1024 * 1024
    response = upload(member, content=b"x" * (1024 * 1024 + 1))
    assert response.status_code == 400
    assert "1 MB" in str(response.json())
    assert keys(bucket) == []


def test_list_filters_and_edit(bucket, member, project):
    Project.objects.create(slug="other", name="Other")
    pk = upload(member, "api.md", description="How billing works").json()["id"]
    upload(member, "ui.md", project="other")
    listing = member.get("/api/v1/documents").json()
    assert listing["count"] == 2
    found = member.get("/api/v1/documents?project=coordinator&q=billing works").json()
    assert [item["id"] for item in found["items"]] == [pk]
    assert member.get("/api/v1/documents?q=nothing").json()["count"] == 0
    assert member.get("/api/v1/documents?limit=0").status_code == 400
    edited = member.patch(
        f"/api/v1/documents/{pk}", {"title": "Billing API"}, content_type="application/json"
    )
    assert edited.json()["title"] == "Billing API"
    assert edited.json()["description"] == "How billing works"
    empty = member.patch(f"/api/v1/documents/{pk}", {}, content_type="application/json")
    assert empty.status_code == 400


def test_everything_else_works_while_the_storage_is_off(
    bucket, member, api_client, project, offline
):
    pk = upload(member).json()["id"]
    offline()
    started = time.monotonic()
    # Names, versions and the rest of the app still answer.
    assert member.get("/api/v1/documents").json()["count"] == 1
    assert member.get(f"/api/v1/documents/{pk}").json()["current"]["number"] == 1
    assert member.get("/api/v1/tasks").status_code == 200
    assert member.get("/api/v1/dashboard/workspace").status_code == 200
    status = member.get("/api/v1/documents/storage").json()
    assert status["available"] is False and "not responding" in status["detail"]
    # Opening or saving says so instead of failing with a server error.
    for client in (member, api_client):
        for path in ("file", "text"):
            response = client.get(f"/api/v1/documents/{pk}/{path}")
            assert response.status_code == 503
            assert "not responding" in response.json()["detail"]
    assert upload(member, "new.md").status_code == 503
    assert ProjectDocument.objects.count() == 1 and DocumentVersion.objects.count() == 1
    assert time.monotonic() - started < 10


def test_storage_recovers_by_itself(bucket, member, project, offline, settings, s3_server):
    pk = upload(member).json()["id"]
    offline()
    assert member.get("/api/v1/documents/storage").json()["available"] is False
    settings.DOCUMENT_S3_ENDPOINT = s3_server
    assert body(member.get(f"/api/v1/documents/{pk}/file")) == b"# Guide\n"
    assert member.get("/api/v1/documents/storage").json()["available"] is True


def test_an_unanswering_host_does_not_hang_the_page(member, project, settings):
    """A powered-off VPN peer drops packets instead of refusing them."""
    with socket.socket() as silent:
        silent.bind(("127.0.0.1", 0))
        silent.listen(1)
        settings.DOCUMENT_S3_ENDPOINT = f"http://127.0.0.1:{silent.getsockname()[1]}"
        settings.DOCUMENT_S3_ACCESS_KEY = "silent"
        settings.DOCUMENT_S3_READ_TIMEOUT = 1
        cache.delete(store.STATUS_KEY)
        started = time.monotonic()
        assert member.get("/api/v1/documents/storage").json()["available"] is False
        assert time.monotonic() - started < 5
        # Remembered, so the next page does not wait again.
        started = time.monotonic()
        member.get("/api/v1/documents/storage")
        assert time.monotonic() - started < 0.5
    cache.delete(store.STATUS_KEY)


def test_not_set_up_yet(member, project, settings):
    settings.DOCUMENT_S3_ENDPOINT = ""
    assert member.get("/api/v1/documents/storage").json()["available"] is False
    assert upload(member).status_code == 503


def test_file_missing_from_the_bucket(bucket, member, project):
    pk = upload(member).json()["id"]
    bucket.delete_object(Bucket=BUCKET, Key=keys(bucket)[0])
    assert member.get(f"/api/v1/documents/{pk}/file").status_code == 410
    # One missing file does not mean the storage is off.
    assert member.get("/api/v1/documents/storage").json()["available"] is True


def test_storage_failing_half_way_is_an_error_not_a_short_file(
    bucket, member, project, monkeypatch
):
    from botocore.exceptions import IncompleteReadError
    from botocore.response import StreamingBody

    pk = upload(member).json()["id"]

    def cut(self, amt=None):
        raise IncompleteReadError(actual_bytes=1, expected_bytes=8)

    monkeypatch.setattr(StreamingBody, "read", cut)
    assert member.get(f"/api/v1/documents/{pk}/file").status_code == 503


def test_wrong_keys_read_as_unavailable(bucket, member, project, settings):
    pk = upload(member).json()["id"]
    settings.DOCUMENT_S3_BUCKET = "does-not-exist"
    cache.delete(store.STATUS_KEY)
    assert member.get(f"/api/v1/documents/{pk}/file").status_code in {410, 503}
    assert upload(member, "x.md").status_code == 503


# Agent tools, end to end through the live HTTP API.


@pytest.fixture
def agent_tools(live_server, monkeypatch, project, bucket):
    from coordinator.models import Agent

    agent = Agent(name="writer")
    key = agent.set_new_api_key()
    agent.save()
    monkeypatch.setenv("COORDINATOR_URL", live_server.url)
    monkeypatch.setenv("COORDINATOR_API_KEY", key)
    return tools


@pytest.mark.django_db(transaction=True)
def test_agent_tools_round_trip(agent_tools, tmp_path):
    source = tmp_path / "diagram.png"
    source.write_bytes(b"\x89PNG\x00" * 3000)
    image = agent_tools.create_document("coordinator", "Diagram", path=str(source))
    note = agent_tools.create_document(
        "coordinator", "Decisions", text="Use Postgres.", filename="decisions.md"
    )
    listing = agent_tools.list_documents(project="coordinator", search="decisions")
    assert [item["id"] for item in listing["items"]] == [note["id"]]
    assert agent_tools.read_document(note["id"])["text"] == "Use Postgres."
    saved = agent_tools.save_document_version(note["id"], 1, text="Use Postgres 17.")
    assert saved["current"]["number"] == 2
    with pytest.raises(RuntimeError, match="409"):
        agent_tools.save_document_version(note["id"], 1, text="stale")
    with pytest.raises(RuntimeError, match="415"):
        agent_tools.read_document(image["id"])

    folder = tmp_path / "out"
    folder.mkdir()
    result = agent_tools.download_document(image["id"], str(folder))
    assert (folder / "diagram.png").read_bytes() == source.read_bytes()
    assert result == {"path": str(folder / "diagram.png"), "bytes": 15000, "version": 1}
    with pytest.raises(ValueError, match="already exists"):
        agent_tools.download_document(image["id"], str(folder))
    older = agent_tools.download_document(note["id"], str(folder / "v1.md"), version=1)
    assert (folder / "v1.md").read_text() == "Use Postgres." and older["version"] == 1
    assert sorted(item.name for item in folder.iterdir()) == ["diagram.png", "v1.md"]


@pytest.mark.django_db(transaction=True)
def test_agent_tools_while_the_storage_is_off(agent_tools, tmp_path, offline):
    note = agent_tools.create_document("coordinator", "N", text="x", filename="n.md")
    offline()
    assert agent_tools.list_documents()["count"] == 1
    with pytest.raises(RuntimeError, match="503.*not responding"):
        agent_tools.read_document(note["id"])
    with pytest.raises(RuntimeError, match="503.*not responding"):
        agent_tools.download_document(note["id"], str(tmp_path / "n.md"))
    assert list(tmp_path.iterdir()) == []


def test_damaged_download_is_discarded(monkeypatch, tmp_path):
    monkeypatch.setenv("COORDINATOR_API_KEY", "k")
    document = {"filename": "a.md", "current": {"number": 1}}

    def handle(request):
        if request.url.path.endswith("/file"):
            return httpx.Response(200, content=b"half", headers={"X-Document-SHA256": "0" * 64})
        return httpx.Response(200, json=document)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        monkeypatch.setattr(httpx, "request", client.request)
        monkeypatch.setattr(httpx, "stream", client.stream)
        with pytest.raises(RuntimeError, match="incomplete"):
            tools.download_document(1, str(tmp_path / "a.md"))
    assert list(tmp_path.iterdir()) == []


def test_document_tools_need_exactly_one_source(tmp_path):
    with pytest.raises(ValueError, match="either"):
        tools.create_document("p", "T")
    with pytest.raises(ValueError, match="either"):
        tools.save_document_version(1, 1, path="a", text="b")
    with pytest.raises(ValueError, match="not a file"):
        tools.create_document("p", "T", path=str(tmp_path))

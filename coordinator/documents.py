"""Project documents: metadata in the main database, files in the document bucket."""

import hashlib
import io
import mimetypes
import uuid
from urllib.parse import quote

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_field, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import document_store as store
from .auth import get_agent, human_actor
from .errors import TaskError
from .models import DocumentVersion, Project, ProjectDocument
from .openapi import PAGINATION_PARAMS, paginated, query
from .pagination import TaskPagination
from .realtime import dispatch_notification
from .services import locked, retry_sqlite

TEXT_TYPES = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".json": "application/json",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
    ".toml": "application/toml",
}
DEFAULT_TEXT_LIMIT = 40_000
MAX_TEXT_LIMIT = 200_000


def actor_label(request):
    """Who changed a document. Agent keys never carry a human identity."""
    agent = get_agent(request)
    if agent:
        return f"agent:{agent.name}"
    return human_actor(request) or ""


def clean_filename(value):
    name = value.replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not name or name in {".", ".."} or any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise serializers.ValidationError("Enter a file name, for example architecture.md")
    if len(name) > 200:
        raise serializers.ValidationError("File names are limited to 200 characters")
    return name


def content_type_for(filename):
    """Decided from the name: the type a client declares is not trusted."""
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return TEXT_TYPES.get(suffix) or mimetypes.guess_type(filename)[0] or "application/octet-stream"


class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ["number", "content_type", "size", "sha256", "created_at", "created_by"]
        # Read-only fields carry no database-specific limits into the API contract.
        read_only_fields = fields


class DocumentSerializer(serializers.ModelSerializer):
    project = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    project_name = serializers.CharField(source="project.name")
    current = serializers.SerializerMethodField()

    class Meta:
        model = ProjectDocument
        fields = [
            "id",
            "project",
            "project_name",
            "title",
            "filename",
            "description",
            "created_at",
            "updated_at",
            "updated_by",
            "current",
        ]

    @extend_schema_field(DocumentVersionSerializer)
    def get_current(self, document):
        return DocumentVersionSerializer(document.versions.all()[0]).data


class DocumentDetailSerializer(DocumentSerializer):
    versions = DocumentVersionSerializer(many=True)

    class Meta(DocumentSerializer.Meta):
        fields = DocumentSerializer.Meta.fields + ["versions"]


class FileInput(serializers.Serializer):
    """The new file: an upload (multipart) or text written directly (JSON)."""

    file = serializers.FileField(required=False, allow_empty_file=True, write_only=True)
    text = serializers.CharField(
        required=False, allow_blank=True, trim_whitespace=False, write_only=True
    )

    def validate(self, data):
        if ("file" in data) == ("text" in data):
            raise serializers.ValidationError({"file": "Send either a file or text."})
        limit = settings.DOCUMENT_MAX_BYTES
        size = data["file"].size if "file" in data else len(data["text"].encode())
        if size > limit:
            raise serializers.ValidationError(
                {"file": f"Documents are limited to {limit // (1024 * 1024)} MB."}
            )
        return data


class DocumentInput(FileInput):
    project = serializers.SlugField()
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    description = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    filename = serializers.CharField(max_length=400, required=False)

    def validate_filename(self, value):
        return clean_filename(value)

    def validate(self, data):
        data = super().validate(data)
        if "filename" not in data:
            if "file" not in data:
                raise serializers.ValidationError({"filename": "This field is required."})
            try:
                data["filename"] = clean_filename(data["file"].name)
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({"filename": exc.detail}) from None
        return data


class VersionInput(FileInput):
    base_version = serializers.IntegerField(
        min_value=1,
        required=False,
        help_text="The version you edited. Refused with 409 if a newer one exists.",
    )


class DocumentEdit(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(max_length=1000, required=False, allow_blank=True)


def upload(project, filename, data):
    """Store the bytes first: a row must never point at a file that was not saved."""
    source = data["file"] if "file" in data else io.BytesIO(data["text"].encode())
    digest, size = hashlib.sha256(), 0
    source.seek(0)
    while block := source.read(1024 * 1024):
        digest.update(block)
        size += len(block)
    source.seek(0)
    key = f"projects/{project.slug}/{uuid.uuid4().hex}"
    content_type = content_type_for(filename)
    store.put(key, source, size, content_type)
    return dict(storage_key=key, size=size, sha256=digest.hexdigest(), content_type=content_type)


def announce(event_type):
    transaction.on_commit(
        lambda: dispatch_notification(event_type, subject="documents"), robust=True
    )


def duplicate(filename):
    return TaskError(
        f"This project already has a document named {filename}. "
        "Save a new version of it, or use another file name.",
        409,
    )


@retry_sqlite
@transaction.atomic
def _insert(project, actor, values, stored):
    document = ProjectDocument.objects.create(project=project, updated_by=actor, **values)
    DocumentVersion.objects.create(document=document, number=1, created_by=actor, **stored)
    announce("document.created")
    return document


def create_document(actor, data):
    project = Project.objects.filter(slug=data["project"]).first()
    if project is None:
        raise TaskError("Project not found", 404)
    filename = data["filename"]
    if project.documents.filter(filename=filename, archived_at=None).exists():
        raise duplicate(filename)
    values = dict(
        filename=filename,
        title=data.get("title") or filename,
        description=data.get("description", ""),
    )
    stored = upload(project, filename, data)
    try:
        return _insert(project, actor, values, stored)
    except IntegrityError:
        store.discard(stored["storage_key"])
        raise duplicate(filename) from None
    except Exception:
        store.discard(stored["storage_key"])
        raise


def get_document(pk):
    document = active_documents().filter(pk=pk).first()
    if document is None:
        raise TaskError("Document not found", 404)
    return document


def lock_document(pk):
    document = locked(ProjectDocument.objects.filter(pk=pk, archived_at=None)).first()
    if document is None:
        raise TaskError("Document not found", 404)
    return document


@retry_sqlite
@transaction.atomic
def _append(pk, actor, stored, base_version):
    document = lock_document(pk)
    latest = document.versions.order_by("-number").values_list("number", flat=True)[0]
    if base_version is not None and base_version != latest:
        raise TaskError(
            f"Version {latest} was saved after the one you edited ({base_version}). "
            "Read it before saving yours.",
            409,
        )
    DocumentVersion.objects.create(document=document, number=latest + 1, created_by=actor, **stored)
    document.updated_by = actor
    document.save(update_fields=["updated_by", "updated_at"])
    announce("document.version_added")


def add_version(pk, actor, data):
    document = get_document(pk)
    base = data.get("base_version")
    stored = upload(document.project, document.filename, data)
    try:
        _append(pk, actor, stored, base)
    except Exception:
        store.discard(stored["storage_key"])
        raise


@retry_sqlite
@transaction.atomic
def edit_document(pk, actor, changes):
    document = lock_document(pk)
    for name, value in changes.items():
        setattr(document, name, value)
    document.updated_by = actor
    document.save(update_fields=[*changes, "updated_by", "updated_at"])
    announce("document.edited")


@retry_sqlite
@transaction.atomic
def archive_document(pk, actor):
    document = lock_document(pk)
    document.archived_at = timezone.now()
    document.archived_by = actor
    document.save(update_fields=["archived_at", "archived_by"])
    announce("document.archived")


def active_documents():
    return (
        ProjectDocument.objects.filter(archived_at=None)
        .select_related("project")
        .prefetch_related("versions")
    )


def pick_version(document, request):
    raw = request.query_params.get("version")
    versions = list(document.versions.all())
    if raw is None:
        return versions[0]
    for version in versions:
        if str(version.number) == raw:
            return version
    raise TaskError("Document version not found", 404)


def number_param(request, name, default, maximum):
    raw = request.query_params.get(name)
    if raw is None:
        return default
    if not raw.isascii() or not raw.isdigit() or len(raw) > 12 or int(raw) > maximum:
        raise TaskError(f"{name} must be a whole number up to {maximum}", 400)
    return int(raw)


DOCUMENT_PAGE = paginated("DocumentPage", DocumentSerializer())
VERSION_PARAM = query("version", "Version number (default: the newest).", int)


@method_decorator(never_cache, name="dispatch")
class DocumentsView(APIView):
    parser_classes = [MultiPartParser, JSONParser]

    @extend_schema(
        operation_id="documents_list",
        parameters=[
            query("project", "Project slug."),
            query("q", "Search titles, file names and descriptions."),
            *PAGINATION_PARAMS,
        ],
        responses=DOCUMENT_PAGE,
    )
    def get(self, request):
        """List documents. Answers from the main database even if the storage is off."""
        documents = active_documents()
        if project := request.query_params.get("project"):
            documents = documents.filter(project__slug=project)
        for word in request.query_params.get("q", "")[:300].split():
            documents = documents.filter(
                Q(title__icontains=word)
                | Q(filename__icontains=word)
                | Q(description__icontains=word)
            )
        paginator = TaskPagination()
        page = paginator.paginate_queryset(documents, request, view=self)
        return paginator.get_paginated_response(DocumentSerializer(page, many=True).data)

    @extend_schema(
        operation_id="documents_create",
        request=DocumentInput,
        responses={201: DocumentDetailSerializer},
    )
    def post(self, request):
        data = DocumentInput(data=request.data)
        data.is_valid(raise_exception=True)
        document = create_document(actor_label(request), data.validated_data)
        return Response(DocumentDetailSerializer(get_document(document.pk)).data, status=201)


@method_decorator(never_cache, name="dispatch")
class DocumentStorageView(APIView):
    @extend_schema(
        operation_id="documents_storage",
        responses=inline_serializer(
            "DocumentStorage",
            {
                "available": serializers.BooleanField(),
                "detail": serializers.CharField(),
                "max_bytes": serializers.IntegerField(),
            },
        ),
    )
    def get(self, request):
        """Whether files can be opened and saved right now."""
        available = store.available()
        return Response(
            {
                "available": available,
                "detail": "" if available else store.OFFLINE_MESSAGE,
                "max_bytes": settings.DOCUMENT_MAX_BYTES,
            }
        )


@method_decorator(never_cache, name="dispatch")
class DocumentDetailView(APIView):
    @extend_schema(operation_id="documents_retrieve", responses=DocumentDetailSerializer)
    def get(self, request, pk):
        return Response(DocumentDetailSerializer(get_document(pk)).data)

    @extend_schema(
        operation_id="documents_update", request=DocumentEdit, responses=DocumentDetailSerializer
    )
    def patch(self, request, pk):
        data = DocumentEdit(data=request.data)
        data.is_valid(raise_exception=True)
        if not data.validated_data:
            raise TaskError("Send a title or a description to change", 400)
        edit_document(pk, actor_label(request), data.validated_data)
        return Response(DocumentDetailSerializer(get_document(pk)).data)

    @extend_schema(operation_id="documents_archive", responses={204: None})
    def delete(self, request, pk):
        """Hide a document; its files are kept. Agents add documents, people remove them."""
        if get_agent(request):
            raise PermissionDenied("Only people can remove documents.")
        archive_document(pk, actor_label(request))
        return Response(status=204)


@method_decorator(never_cache, name="dispatch")
class DocumentVersionsView(APIView):
    parser_classes = [MultiPartParser, JSONParser]

    @extend_schema(
        operation_id="documents_add_version",
        request=VersionInput,
        responses={201: DocumentDetailSerializer},
    )
    def post(self, request, pk):
        data = VersionInput(data=request.data)
        data.is_valid(raise_exception=True)
        add_version(pk, actor_label(request), data.validated_data)
        return Response(DocumentDetailSerializer(get_document(pk)).data, status=201)


@method_decorator(never_cache, name="dispatch")
class DocumentFileView(APIView):
    @extend_schema(
        operation_id="documents_file",
        parameters=[VERSION_PARAM],
        responses={(200, "application/octet-stream"): OpenApiTypes.BINARY},
    )
    def get(self, request, pk):
        document = get_document(pk)
        version = pick_version(document, request)
        response = HttpResponse(store.read(version.storage_key), content_type=version.content_type)
        # Uploaded HTML or SVG must never run on this origin.
        response["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(document.filename)}"
        response["Content-Security-Policy"] = "sandbox; default-src 'none'"
        response["X-Content-Type-Options"] = "nosniff"
        response["X-Document-SHA256"] = version.sha256
        return response


@method_decorator(never_cache, name="dispatch")
class DocumentTextView(APIView):
    @extend_schema(
        operation_id="documents_text",
        parameters=[
            VERSION_PARAM,
            query("offset", "First character to return.", int),
            query("limit", f"Characters to return, up to {MAX_TEXT_LIMIT}.", int),
        ],
        responses=inline_serializer(
            "DocumentText",
            {
                "id": serializers.IntegerField(),
                "title": serializers.CharField(),
                "filename": serializers.CharField(),
                "version": serializers.IntegerField(),
                "text": serializers.CharField(),
                "length": serializers.IntegerField(),
                "next_offset": serializers.IntegerField(allow_null=True),
            },
        ),
    )
    def get(self, request, pk):
        """Read a text document in parts. Other formats answer 415: download the file."""
        document = get_document(pk)
        version = pick_version(document, request)
        offset = number_param(request, "offset", 0, 10**9)
        limit = number_param(request, "limit", DEFAULT_TEXT_LIMIT, MAX_TEXT_LIMIT)
        if not limit:
            raise TaskError("limit must be at least 1", 400)
        try:
            text = store.read(version.storage_key).decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError
        except ValueError:
            raise TaskError(
                f"{document.filename} is not a text file. Download it instead.", 415
            ) from None
        end = offset + limit
        return Response(
            {
                "id": document.pk,
                "title": document.title,
                "filename": document.filename,
                "version": version.number,
                "text": text[offset:end],
                "length": len(text),
                "next_offset": end if end < len(text) else None,
            }
        )

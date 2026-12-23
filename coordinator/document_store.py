"""S3-compatible bucket holding project document files.

The bucket runs on another host than the task manager, and that host may be off.
Nothing else depends on it: names, notes and versions live in the main database,
so every call here is bounded and a failure is reported as DocumentStoreOffline.
"""

import logging
from functools import lru_cache

from django.conf import settings
from django.core.cache import cache

from .errors import TaskError

logger = logging.getLogger(__name__)

STATUS_KEY = "document-store-available"
STATUS_TTL = 10
OFFLINE_MESSAGE = (
    "The document storage is not responding, so files cannot be opened or saved right now. "
    "Everything else keeps working."
)
MISSING_MESSAGE = "This file is no longer in the document storage."


class DocumentStoreOffline(TaskError):
    def __init__(self, message=OFFLINE_MESSAGE):
        super().__init__(message, 503)


def configured():
    return bool(settings.DOCUMENT_S3_ENDPOINT and settings.DOCUMENT_S3_ACCESS_KEY)


@lru_cache(maxsize=4)
def _client(endpoint, region, access_key, secret_key):
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=region,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(
            connect_timeout=settings.DOCUMENT_S3_CONNECT_TIMEOUT,
            read_timeout=settings.DOCUMENT_S3_READ_TIMEOUT,
            retries={"total_max_attempts": 1},
            s3={"addressing_style": "path"},
            # Plain S3 servers do not all implement the newer default checksums.
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def client():
    if not configured():
        raise DocumentStoreOffline("The document storage has not been set up yet.")
    return _client(
        settings.DOCUMENT_S3_ENDPOINT,
        settings.DOCUMENT_S3_REGION,
        settings.DOCUMENT_S3_ACCESS_KEY,
        settings.DOCUMENT_S3_SECRET_KEY,
    )


def _remember(available):
    try:
        cache.set(STATUS_KEY, available, STATUS_TTL)
    except Exception:  # a paused cache must not turn a stored file into an error
        logger.warning("Could not cache the document storage state", exc_info=True)


def _run(operation, **kwargs):
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        result = getattr(client(), operation)(Bucket=settings.DOCUMENT_S3_BUCKET, **kwargs)
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if operation == "get_object" and code in {"NoSuchKey", "404"}:
            raise TaskError(MISSING_MESSAGE, 410) from None
        # The code never contains credentials; the full message may name the key id.
        logger.error("Document storage refused %s: %s", operation, code)
        _remember(False)
        raise DocumentStoreOffline() from None
    except BotoCoreError as exc:
        logger.warning("Document storage unreachable for %s: %s", operation, type(exc).__name__)
        _remember(False)
        raise DocumentStoreOffline() from None
    _remember(True)
    return result


def put(key, fileobj, size, content_type):
    _run("put_object", Key=key, Body=fileobj, ContentLength=size, ContentType=content_type)


def read(key):
    """The whole file. Sizes are bounded, and a storage failure half way through must
    be an error message rather than a truncated download."""
    from botocore.exceptions import BotoCoreError

    body = _run("get_object", Key=key)["Body"]
    try:
        return body.read()
    except BotoCoreError:
        _remember(False)
        raise DocumentStoreOffline() from None
    finally:
        body.close()


def discard(key):
    """Best-effort removal of an object no version refers to."""
    try:
        _run("delete_object", Key=key)
    except TaskError:
        logger.warning("Left an unreferenced document object behind: %s", key)


def available():
    """Whether files can be opened now; remembered briefly so pages stay fast."""
    if not configured():
        return False
    known = cache.get(STATUS_KEY)
    if known is not None:
        return known
    try:
        _run("head_bucket")
    except DocumentStoreOffline:
        return False
    return True

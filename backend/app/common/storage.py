import hashlib
import hmac
import time
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.errors import NotFound, ValidationFailed

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/webp"}


def storage_root() -> Path:
    root = Path(settings.storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_upload(upload: UploadFile, *, tenant_id: uuid.UUID, patient_id: uuid.UUID) -> tuple[str, int, str, str]:
    filename = Path(upload.filename or "document").name
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationFailed("Unsupported file type")
    if upload.content_type and upload.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValidationFailed("Unsupported content type")
    content = upload.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise ValidationFailed(f"File exceeds {settings.max_upload_mb} MB limit")
    key = f"{tenant_id}/patients/{patient_id}/{uuid.uuid4().hex}{extension}"
    path = storage_root() / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return key, len(content), filename, upload.content_type or "application/octet-stream"


def resolve_storage_key(key: str) -> Path:
    root = storage_root()
    path = (root / key).resolve()
    if root not in path.parents and path != root:
        raise NotFound("File not found")
    if not path.is_file():
        raise NotFound("File not found")
    return path


def _signature(payload: str) -> str:
    return hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()


def sign_download_token(*, resource: str, resource_id: uuid.UUID) -> str:
    expires = int(time.time()) + settings.download_url_ttl_minutes * 60
    payload = f"{resource}:{resource_id}:{expires}"
    return f"{payload}:{_signature(payload)}"


def verify_download_token(token: str, *, resource: str, resource_id: uuid.UUID) -> None:
    parts = token.split(":")
    if len(parts) != 4:
        raise ValidationFailed("Invalid download token")
    token_resource, token_id, expires, signature = parts
    if token_resource != resource or token_id != str(resource_id):
        raise ValidationFailed("Invalid download token")
    if int(expires) < int(time.time()):
        raise ValidationFailed("Download link expired")
    if not hmac.compare_digest(signature, _signature(f"{token_resource}:{token_id}:{expires}")):
        raise ValidationFailed("Invalid download token")

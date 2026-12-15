from pathlib import Path
from typing import Optional, Protocol
import uuid

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import BadRequestError
from app.core.logging import get_logger

logger = get_logger(__name__)

# Common magic-byte signatures for supported audio containers
AUDIO_MAGIC_SIGNATURES = (
    b"RIFF",          # WAV
    b"ID3",           # MP3 ID3 tag
    b"\xff\xfb",      # MP3 frame sync
    b"\xff\xf3",      # MP3 frame sync
    b"\xff\xf2",      # MP3 frame sync
    b"OggS",          # OGG
    b"\x1a\x45\xdf\xa3",  # WebM / Matroska
)


class StorageBackend(Protocol):
    def save_bytes(self, key: str, data: bytes, content_type: str, container_kind: str = "audio") -> str:
        ...

    def read_bytes(self, key_or_url: str, container_kind: str = "audio") -> bytes:
        ...

    def get_local_path(self, key_or_url: str) -> Optional[Path]:
        ...


class LocalStorageBackend:
    """Local filesystem storage for development and testing."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save_bytes(self, key: str, data: bytes, content_type: str, container_kind: str = "audio") -> str:
        target = self.root / container_kind / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return f"local://{container_kind}/{key}"

    def read_bytes(self, key_or_url: str, container_kind: str = "audio") -> bytes:
        path = self.get_local_path(key_or_url)
        if path is None or not path.exists():
            raise FileNotFoundError(f"Stored object not found: {key_or_url}")
        return path.read_bytes()

    def get_local_path(self, key_or_url: str) -> Optional[Path]:
        if key_or_url.startswith("local://"):
            rel = key_or_url.removeprefix("local://")
            return self.root / rel
        return self.root / key_or_url


class AzureBlobStorageBackend:
    """Azure Blob Storage backend for production AKS deployments."""

    def __init__(self, connection_string: str, audio_container: str, reports_container: str) -> None:
        from azure.storage.blob import BlobServiceClient, ContentSettings

        self._content_settings_cls = ContentSettings
        self._client = BlobServiceClient.from_connection_string(connection_string)
        self._containers = {
            "audio": audio_container,
            "reports": reports_container,
        }
        for container_name in self._containers.values():
            container_client = self._client.get_container_client(container_name)
            if not container_client.exists():
                container_client.create_container()

    def save_bytes(self, key: str, data: bytes, content_type: str, container_kind: str = "audio") -> str:
        container_name = self._containers.get(container_kind, self._containers["audio"])
        blob_client = self._client.get_blob_client(container=container_name, blob=key)
        blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=self._content_settings_cls(content_type=content_type),
        )
        return f"azure://{container_name}/{key}"

    def read_bytes(self, key_or_url: str, container_kind: str = "audio") -> bytes:
        if key_or_url.startswith("azure://"):
            rest = key_or_url.removeprefix("azure://")
            container_name, blob_name = rest.split("/", 1)
        else:
            container_name = self._containers.get(container_kind, self._containers["audio"])
            blob_name = key_or_url
        blob_client = self._client.get_blob_client(container=container_name, blob=blob_name)
        return blob_client.download_blob().readall()

    def get_local_path(self, key_or_url: str) -> Optional[Path]:
        return None


def get_storage_backend() -> StorageBackend:
    settings = get_settings()
    if settings.storage_backend.lower() == "azure" and settings.azure_storage_connection_string:
        try:
            return AzureBlobStorageBackend(
                connection_string=settings.azure_storage_connection_string,
                audio_container=settings.azure_storage_container_audio,
                reports_container=settings.azure_storage_container_reports,
            )
        except Exception as exc:
            logger.warning("Falling back to local storage because Azure Blob init failed: %s", exc)
    return LocalStorageBackend(settings.storage_root)


def validate_audio_upload(filename: str | None, content_type: str | None, payload: bytes) -> str:
    """Validate audio extension, size, and basic binary signature."""
    settings = get_settings()
    if not filename:
        raise BadRequestError("Audio filename is required.")

    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_audio_ext_set:
        raise BadRequestError(
            f"Unsupported audio format '{ext}'. Allowed formats: {sorted(settings.allowed_audio_ext_set)}"
        )

    if not payload:
        raise BadRequestError("Uploaded audio file is empty.")

    if len(payload) > settings.max_audio_size_bytes:
        raise BadRequestError(
            f"Audio file exceeds maximum size of {settings.max_audio_size_mb} MB."
        )

    if content_type and not (
        content_type.startswith("audio/") or content_type in ("video/webm", "application/octet-stream")
    ):
        raise BadRequestError(f"Unsupported audio MIME type: {content_type}")

    # Validate container header for standard formats (m4a uses ftyp box at offset 4)
    has_ftyp = len(payload) >= 8 and payload[4:8] == b"ftyp"
    has_known_magic = any(payload.startswith(sig) for sig in AUDIO_MAGIC_SIGNATURES)
    if not (has_known_magic or has_ftyp):
        raise BadRequestError("Invalid or corrupted audio file header.")

    return ext


async def store_audio_file(
    interview_id: str,
    question_id: str,
    file: UploadFile,
) -> tuple[str, str, int]:
    """Read, validate, and persist an uploaded audio recording."""
    payload = await file.read()
    ext = validate_audio_upload(file.filename, file.content_type, payload)
    recording_id = str(uuid.uuid4())
    object_key = f"{interview_id}/{question_id}/{recording_id}{ext}"
    backend = get_storage_backend()
    audio_url = backend.save_bytes(
        key=object_key,
        data=payload,
        content_type=file.content_type or "audio/webm",
        container_kind="audio",
    )
    return recording_id, audio_url, len(payload)

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import uuid

from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_FOLDERS = {"profile", "projects", "blog"}
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
PIL_FORMAT_TO_EXT = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}


class UploadValidationError(ValueError):
    """Raised when an uploaded image fails security or format validation."""


@dataclass(frozen=True)
class SavedUpload:
    filename: str
    original_filename: str
    folder: str
    relative_path: str
    mime_type: str
    file_size: int
    width: int
    height: int


def validate_and_save_image(
    file_storage: FileStorage | None,
    folder: str,
    upload_root: Path,
    max_bytes: int,
) -> SavedUpload:
    """Validate an uploaded image strictly and persist it to local filesystem storage."""
    if folder not in ALLOWED_FOLDERS:
        raise UploadValidationError("Invalid upload destination folder.")

    if file_storage is None or not file_storage.filename:
        raise UploadValidationError("Please choose an image file to upload.")

    original_name = secure_filename(file_storage.filename)
    if not original_name or "." not in original_name:
        raise UploadValidationError("Invalid image filename.")

    ext = original_name.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadValidationError(
            "Unsupported file format. Allowed formats: JPG, JPEG, PNG, WEBP."
        )

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise UploadValidationError("Uploaded file is empty.")

    if len(raw_bytes) > max_bytes:
        limit_mb = max_bytes / (1024 * 1024)
        raise UploadValidationError(f"File exceeds maximum size limit ({limit_mb:.0f} MB).")

    client_mime = (file_storage.mimetype or "").lower()
    if client_mime and client_mime not in ALLOWED_MIME_TYPES and client_mime != "application/octet-stream":
        raise UploadValidationError("Invalid MIME type. Only JPG, PNG, and WEBP images are allowed.")

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            width, height = img.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise UploadValidationError("Uploaded file is not a valid image.") from exc

    if img_format not in PIL_FORMAT_TO_EXT:
        raise UploadValidationError(
            "Image content does not match an allowed format (JPG, PNG, WEBP)."
        )

    canonical_ext, canonical_mime = PIL_FORMAT_TO_EXT[img_format]
    safe_stem = Path(original_name).stem[:40] or "image"
    unique_filename = f"{safe_stem}-{uuid.uuid4().hex[:12]}.{canonical_ext}"

    root_resolved = upload_root.resolve()
    dest_dir = (root_resolved / folder).resolve()
    if root_resolved not in dest_dir.parents:
        raise UploadValidationError("Invalid upload path.")

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = (dest_dir / unique_filename).resolve()
    if dest_dir not in dest_file.parents:
        raise UploadValidationError("Invalid file destination path.")

    dest_file.write_bytes(raw_bytes)

    return SavedUpload(
        filename=unique_filename,
        original_filename=original_name,
        folder=folder,
        relative_path=f"uploads/{folder}/{unique_filename}",
        mime_type=canonical_mime,
        file_size=len(raw_bytes),
        width=width,
        height=height,
    )


def delete_upload_file(relative_path: str | None, static_root: Path) -> bool:
    """Safely remove an uploaded file under static/uploads without risking path traversal."""
    if not relative_path:
        return False
    normalized = relative_path.lstrip("/").replace("\\", "/")
    if not normalized.startswith("uploads/"):
        return False

    uploads_root = (static_root / "uploads").resolve()
    target = (static_root / normalized).resolve()
    if uploads_root not in target.parents:
        return False
    if target.is_file():
        target.unlink()
        return True
    return False

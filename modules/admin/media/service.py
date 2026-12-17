from pathlib import Path

from werkzeug.datastructures import FileStorage

from modules.admin.media.model import MediaAsset
from modules.admin.media.repository import MediaRepository
from utils.uploads import (
    UploadValidationError,
    delete_upload_file,
    validate_and_save_image,
)


class MediaService:
    """Business logic for local filesystem media management."""

    def __init__(self, repository: MediaRepository) -> None:
        self._repository = repository

    def list_assets(
        self,
        search: str = "",
        folder: str = "",
        page: int = 1,
        per_page: int = 24,
    ):
        valid_folder = folder if folder in {"profile", "projects", "blog"} else ""
        return self._repository.list_paginated(
            search=search,
            folder=valid_folder,
            page=max(1, page),
            per_page=per_page,
        )

    def get_asset(self, asset_id: int) -> MediaAsset | None:
        return self._repository.get_by_id(asset_id)

    def upload_image(
        self,
        file_storage: FileStorage | None,
        folder: str,
        upload_root: Path,
        max_bytes: int,
        alt_text: str = "",
    ) -> MediaAsset:
        saved = validate_and_save_image(
            file_storage=file_storage,
            folder=folder,
            upload_root=upload_root,
            max_bytes=max_bytes,
        )
        asset = MediaAsset(
            filename=saved.filename,
            original_filename=saved.original_filename,
            folder=saved.folder,
            relative_path=saved.relative_path,
            mime_type=saved.mime_type,
            file_size=saved.file_size,
            width=saved.width,
            height=saved.height,
            alt_text=(alt_text or "").strip()[:255],
        )
        return self._repository.create(asset)

    def update_alt_text(self, asset_id: int, alt_text: str) -> MediaAsset:
        asset = self._repository.get_by_id(asset_id)
        if asset is None:
            raise UploadValidationError("Media asset not found.")
        asset.alt_text = (alt_text or "").strip()[:255]
        return self._repository.update(asset)

    def delete_asset(self, asset_id: int, static_root: Path) -> None:
        asset = self._repository.get_by_id(asset_id)
        if asset is None:
            raise UploadValidationError("Media asset not found.")
        relative_path = asset.relative_path
        self._repository.clear_references_and_delete(asset)
        delete_upload_file(relative_path, static_root)

    def delete_by_path(self, relative_path: str | None, static_root: Path) -> None:
        if not relative_path:
            return
        asset = self._repository.get_by_relative_path(relative_path)
        if asset is not None:
            self._repository.clear_references_and_delete(asset)
        delete_upload_file(relative_path, static_root)

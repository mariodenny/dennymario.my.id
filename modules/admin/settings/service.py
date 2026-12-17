from pathlib import Path
from urllib.parse import urlparse

from werkzeug.datastructures import FileStorage

from modules.admin.media.service import MediaService
from modules.admin.settings.model import SiteSetting
from modules.admin.settings.repository import SiteSettingRepository


class SettingsValidationError(ValueError):
    """Raised when site settings validation fails."""


class SiteSettingService:
    """Business logic for site-wide configuration and SEO defaults."""

    def __init__(
        self,
        repository: SiteSettingRepository,
        media_service: MediaService,
    ) -> None:
        self._repository = repository
        self._media_service = media_service

    def get_settings(self) -> SiteSetting:
        setting = self._repository.get_first()
        if setting is None:
            setting = self._repository.create(SiteSetting())
        return setting

    def update_settings(
        self,
        data: dict[str, str],
        favicon_file: FileStorage | None,
        remove_favicon: bool,
        upload_root: Path,
        static_root: Path,
        max_bytes: int,
    ) -> SiteSetting:
        setting = self.get_settings()

        website_name = (data.get("website_name") or "").strip()
        website_description = (data.get("website_description") or "").strip()
        website_url = (data.get("website_url") or "").strip().rstrip("/")
        default_seo_title = (data.get("default_seo_title") or "").strip()
        default_seo_description = (data.get("default_seo_description") or "").strip()
        footer_text = (data.get("footer_text") or "").strip()

        if not website_name:
            raise SettingsValidationError("Website name is required.")
        if not website_url:
            raise SettingsValidationError("Website URL is required.")
        parsed = urlparse(website_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise SettingsValidationError("Website URL must be a valid http:// or https:// URL.")
        if not default_seo_title:
            raise SettingsValidationError("Default SEO title is required.")

        setting.website_name = website_name[:120]
        setting.website_description = website_description[:320]
        setting.website_url = website_url[:255]
        setting.default_seo_title = default_seo_title[:180]
        setting.default_seo_description = default_seo_description[:320]
        setting.footer_text = footer_text[:255]

        if remove_favicon and setting.favicon_path:
            old_path = setting.favicon_path
            setting.favicon_path = None
            self._repository.save(setting)
            self._media_service.delete_by_path(old_path, static_root)

        if favicon_file and favicon_file.filename:
            old_path = setting.favicon_path
            asset = self._media_service.upload_image(
                file_storage=favicon_file,
                folder="profile",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=f"{website_name} favicon",
            )
            setting.favicon_path = asset.relative_path
            self._repository.save(setting)
            if old_path and old_path != asset.relative_path:
                self._media_service.delete_by_path(old_path, static_root)
            return setting

        return self._repository.save(setting)

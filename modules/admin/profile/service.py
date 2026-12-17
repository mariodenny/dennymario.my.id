from pathlib import Path
from urllib.parse import urlparse

from werkzeug.datastructures import FileStorage

from modules.admin.media.service import MediaService
from modules.admin.profile.model import Profile, SocialLink
from modules.admin.profile.repository import ProfileRepository
from utils.text import sanitize_html


class ProfileValidationError(ValueError):
    """Raised when profile or social link input fails business validation."""


class ProfileService:
    """Business logic layer for profile, hero identity, and social links."""

    def __init__(
        self,
        repository: ProfileRepository,
        media_service: MediaService,
    ) -> None:
        self._repository = repository
        self._media_service = media_service

    def get_profile(self) -> Profile:
        profile = self._repository.get_profile()
        if profile is None:
            profile = self._repository.create_profile(Profile())
        return profile

    def list_social_links(self) -> list[SocialLink]:
        return self._repository.list_social_links()

    def _validate_url(self, url: str, allow_relative: bool = False) -> str:
        cleaned = (url or "").strip()
        if not cleaned:
            return ""
        if allow_relative and (cleaned.startswith("/") or cleaned.startswith("#")):
            return cleaned
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https", "mailto"}:
            raise ProfileValidationError(
                "URL must start with http://, https://, mailto:, or a relative path."
            )
        return cleaned

    def update_profile(
        self,
        data: dict[str, str],
        profile_image_file: FileStorage | None,
        hero_image_file: FileStorage | None,
        remove_profile_image: bool,
        remove_hero_image: bool,
        upload_root: Path,
        static_root: Path,
        max_bytes: int,
    ) -> Profile:
        profile = self.get_profile()

        full_name = (data.get("full_name") or "").strip()
        professional_title = (data.get("professional_title") or "").strip()
        short_bio = (data.get("short_bio") or "").strip()
        hero_description = (data.get("hero_description") or "").strip()
        location = (data.get("location") or "").strip()
        availability_text = (data.get("availability_text") or "").strip()
        hero_cta_text = (data.get("hero_cta_text") or "").strip()
        hero_cta_url = self._validate_url(
            data.get("hero_cta_url") or "/projects", allow_relative=True
        )
        about_content = sanitize_html(data.get("about_content") or "")
        teaching_experience = (data.get("teaching_experience") or "").strip()
        technical_interests = (data.get("technical_interests") or "").strip()
        skills = (data.get("skills") or "").strip()
        contact_email = (data.get("contact_email") or "").strip()

        if not full_name:
            raise ProfileValidationError("Full name is required.")
        if not professional_title:
            raise ProfileValidationError("Professional title is required.")
        if not short_bio:
            raise ProfileValidationError("Short introduction is required.")
        if not hero_cta_text:
            raise ProfileValidationError("CTA label is required.")

        profile.full_name = full_name[:120]
        profile.professional_title = professional_title[:180]
        profile.short_bio = short_bio
        profile.hero_description = hero_description
        profile.location = location[:120]
        profile.availability_text = availability_text[:180]
        profile.hero_cta_text = hero_cta_text[:80]
        profile.hero_cta_url = hero_cta_url[:255]
        profile.about_content = about_content
        profile.teaching_experience = teaching_experience
        profile.technical_interests = technical_interests
        profile.skills = skills
        profile.contact_email = contact_email[:160]

        if remove_profile_image and profile.profile_image:
            old_path = profile.profile_image
            profile.profile_image = None
            self._repository.save_profile(profile)
            self._media_service.delete_by_path(old_path, static_root)

        if remove_hero_image and profile.hero_image:
            old_path = profile.hero_image
            profile.hero_image = None
            self._repository.save_profile(profile)
            self._media_service.delete_by_path(old_path, static_root)

        if profile_image_file and profile_image_file.filename:
            old_path = profile.profile_image
            asset = self._media_service.upload_image(
                file_storage=profile_image_file,
                folder="profile",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=f"Portrait of {full_name}",
            )
            profile.profile_image = asset.relative_path
            self._repository.save_profile(profile)
            if old_path and old_path != asset.relative_path:
                self._media_service.delete_by_path(old_path, static_root)

        if hero_image_file and hero_image_file.filename:
            old_path = profile.hero_image
            asset = self._media_service.upload_image(
                file_storage=hero_image_file,
                folder="profile",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=f"Hero visual for {full_name}",
            )
            profile.hero_image = asset.relative_path
            self._repository.save_profile(profile)
            if old_path and old_path != asset.relative_path:
                self._media_service.delete_by_path(old_path, static_root)

        return self._repository.save_profile(profile)

    def add_social_link(
        self, platform: str, url: str, display_order: int = 0
    ) -> SocialLink:
        cleaned_platform = (platform or "").strip()
        if not cleaned_platform:
            raise ProfileValidationError("Social platform name is required.")
        cleaned_url = self._validate_url(url, allow_relative=False)
        if not cleaned_url:
            raise ProfileValidationError("Social link URL is required.")

        link = SocialLink(
            platform=cleaned_platform[:80],
            url=cleaned_url[:255],
            display_order=int(display_order or 0),
        )
        return self._repository.add_social_link(link)

    def update_social_link(
        self, link_id: int, platform: str, url: str, display_order: int = 0
    ) -> SocialLink:
        link = self._repository.get_social_link(link_id)
        if link is None:
            raise ProfileValidationError("Social link not found.")
        cleaned_platform = (platform or "").strip()
        if not cleaned_platform:
            raise ProfileValidationError("Social platform name is required.")
        cleaned_url = self._validate_url(url, allow_relative=False)
        if not cleaned_url:
            raise ProfileValidationError("Social link URL is required.")
        link.platform = cleaned_platform[:80]
        link.url = cleaned_url[:255]
        link.display_order = int(display_order or 0)
        return self._repository.update_social_link(link)

    def delete_social_link(self, link_id: int) -> None:
        link = self._repository.get_social_link(link_id)
        if link is not None:
            self._repository.delete_social_link(link)

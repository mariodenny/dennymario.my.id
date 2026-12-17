from pathlib import Path
from urllib.parse import urlparse

from werkzeug.datastructures import FileStorage

from modules.admin.media.service import MediaService
from modules.admin.projects.model import Project
from modules.admin.projects.repository import ProjectRepository
from utils.text import sanitize_html, slugify


class ProjectValidationError(ValueError):
    """Raised when project input fails validation."""


class ProjectService:
    """Business logic layer for portfolio projects."""

    def __init__(
        self,
        repository: ProjectRepository,
        media_service: MediaService,
    ) -> None:
        self._repository = repository
        self._media_service = media_service

    def list_projects(
        self,
        search: str = "",
        status: str = "all",
        page: int = 1,
        per_page: int = 12,
    ):
        valid_status = status if status in {"all", "published", "draft"} else "all"
        return self._repository.list_paginated(
            search=search,
            status=valid_status,
            page=max(1, page),
            per_page=per_page,
        )

    def get_project(self, project_id: int) -> Project | None:
        return self._repository.get_by_id(project_id)

    def _validate_optional_url(self, raw_url: str | None, field_name: str) -> str | None:
        cleaned = (raw_url or "").strip()
        if not cleaned:
            return None
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ProjectValidationError(
                f"{field_name} must be a valid http:// or https:// URL."
            )
        return cleaned[:255]

    def _resolve_unique_slug(
        self, title: str, manual_slug: str | None, exclude_id: int | None = None
    ) -> str:
        raw_slug = (manual_slug or "").strip()
        if raw_slug:
            candidate = slugify(raw_slug, fallback="project")
            existing = self._repository.get_by_slug(candidate)
            if existing and existing.id != exclude_id:
                raise ProjectValidationError(
                    f"Slug '{candidate}' is already used by another project."
                )
            return candidate

        base = slugify(title, fallback="project")
        candidate = base
        suffix = 2
        while True:
            existing = self._repository.get_by_slug(candidate)
            if existing is None or existing.id == exclude_id:
                return candidate
            candidate = f"{base}-{suffix}"
            suffix += 1

    def _parse_year(self, raw_year: str | None) -> int | None:
        cleaned = (raw_year or "").strip()
        if not cleaned:
            return None
        try:
            year = int(cleaned)
        except ValueError as exc:
            raise ProjectValidationError("Project year must be a valid 4-digit number.") from exc
        if year < 1990 or year > 2100:
            raise ProjectValidationError("Project year must be between 1990 and 2100.")
        return year

    def create_project(
        self,
        data: dict[str, str],
        cover_file: FileStorage | None,
        upload_root: Path,
        max_bytes: int,
    ) -> Project:
        title = (data.get("title") or "").strip()
        short_description = (data.get("short_description") or "").strip()
        if not title:
            raise ProjectValidationError("Project title is required.")
        if not short_description:
            raise ProjectValidationError("Short description is required.")

        slug = self._resolve_unique_slug(title, data.get("slug"))
        project_url = self._validate_optional_url(data.get("project_url"), "Project URL")
        github_url = self._validate_optional_url(data.get("github_url"), "GitHub URL")
        project_year = self._parse_year(data.get("project_year"))
        content = sanitize_html(data.get("content") or "")
        technologies = (data.get("technologies") or "").strip()[:255]
        is_featured = data.get("is_featured") == "1"
        is_published = data.get("is_published") == "1"

        cover_path = None
        if cover_file and cover_file.filename:
            asset = self._media_service.upload_image(
                file_storage=cover_file,
                folder="projects",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=title,
            )
            cover_path = asset.relative_path

        project = Project(
            title=title[:180],
            slug=slug[:200],
            short_description=short_description[:320],
            content=content,
            cover_image=cover_path,
            project_url=project_url,
            github_url=github_url,
            technologies=technologies,
            project_year=project_year,
            is_featured=is_featured,
            is_published=is_published,
            display_order=self._repository.next_display_order(),
        )
        return self._repository.create(project)

    def update_project(
        self,
        project_id: int,
        data: dict[str, str],
        cover_file: FileStorage | None,
        remove_cover: bool,
        upload_root: Path,
        static_root: Path,
        max_bytes: int,
    ) -> Project:
        project = self._repository.get_by_id(project_id)
        if project is None:
            raise ProjectValidationError("Project not found.")

        title = (data.get("title") or "").strip()
        short_description = (data.get("short_description") or "").strip()
        if not title:
            raise ProjectValidationError("Project title is required.")
        if not short_description:
            raise ProjectValidationError("Short description is required.")

        project.title = title[:180]
        project.slug = self._resolve_unique_slug(
            title, data.get("slug"), exclude_id=project.id
        )[:200]
        project.short_description = short_description[:320]
        project.content = sanitize_html(data.get("content") or "")
        project.project_url = self._validate_optional_url(
            data.get("project_url"), "Project URL"
        )
        project.github_url = self._validate_optional_url(
            data.get("github_url"), "GitHub URL"
        )
        project.technologies = (data.get("technologies") or "").strip()[:255]
        project.project_year = self._parse_year(data.get("project_year"))
        project.is_featured = data.get("is_featured") == "1"
        project.is_published = data.get("is_published") == "1"

        if data.get("display_order", "").strip().isdigit():
            project.display_order = int(data["display_order"])

        if remove_cover and project.cover_image:
            old_path = project.cover_image
            project.cover_image = None
            self._repository.save(project)
            self._media_service.delete_by_path(old_path, static_root)

        if cover_file and cover_file.filename:
            old_path = project.cover_image
            asset = self._media_service.upload_image(
                file_storage=cover_file,
                folder="projects",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=project.title,
            )
            project.cover_image = asset.relative_path
            self._repository.save(project)
            if old_path and old_path != asset.relative_path:
                self._media_service.delete_by_path(old_path, static_root)
            return project

        return self._repository.save(project)

    def delete_project(self, project_id: int, static_root: Path) -> None:
        project = self._repository.get_by_id(project_id)
        if project is None:
            raise ProjectValidationError("Project not found.")
        cover_path = project.cover_image
        self._repository.delete(project)
        if cover_path:
            self._media_service.delete_by_path(cover_path, static_root)

    def toggle_publish(self, project_id: int) -> Project:
        project = self._repository.get_by_id(project_id)
        if project is None:
            raise ProjectValidationError("Project not found.")
        project.is_published = not project.is_published
        return self._repository.save(project)

    def toggle_featured(self, project_id: int) -> Project:
        project = self._repository.get_by_id(project_id)
        if project is None:
            raise ProjectValidationError("Project not found.")
        project.is_featured = not project.is_featured
        return self._repository.save(project)

    def move_order(self, project_id: int, direction: str) -> None:
        projects = self._repository.list_all_ordered()
        for idx, item in enumerate(projects):
            item.display_order = idx + 1

        idx_map = {item.id: idx for idx, item in enumerate(projects)}
        if project_id not in idx_map:
            raise ProjectValidationError("Project not found.")

        pos = idx_map[project_id]
        if direction == "up" and pos > 0:
            projects[pos].display_order, projects[pos - 1].display_order = (
                projects[pos - 1].display_order,
                projects[pos].display_order,
            )
        elif direction == "down" and pos < len(projects) - 1:
            projects[pos].display_order, projects[pos + 1].display_order = (
                projects[pos + 1].display_order,
                projects[pos].display_order,
            )
        self._repository.save_all()

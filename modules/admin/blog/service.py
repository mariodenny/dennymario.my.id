from datetime import datetime, timezone
from pathlib import Path

from werkzeug.datastructures import FileStorage

from modules.admin.blog.model import BlogPost, Category, Tag
from modules.admin.blog.repository import BlogRepository
from modules.admin.media.service import MediaService
from utils.text import JAKARTA_TZ, sanitize_html, slugify, strip_html, utcnow


class BlogValidationError(ValueError):
    """Raised when blog post, category, or tag data fails validation."""


class BlogService:
    """Business logic layer for blog posts, categories, and tags."""

    def __init__(
        self,
        repository: BlogRepository,
        media_service: MediaService,
    ) -> None:
        self._repository = repository
        self._media_service = media_service

    # --- Posts ---
    def list_posts(
        self,
        search: str = "",
        status: str = "all",
        category_id: int | None = None,
        page: int = 1,
        per_page: int = 12,
    ):
        return self._repository.list_posts_paginated(
            search=search,
            status=status,
            category_id=category_id,
            page=max(1, page),
            per_page=per_page,
        )

    def get_post(self, post_id: int) -> BlogPost | None:
        return self._repository.get_post_by_id(post_id)

    def _resolve_unique_post_slug(
        self, title: str, manual_slug: str | None, exclude_id: int | None = None
    ) -> str:
        raw_slug = (manual_slug or "").strip()
        if raw_slug:
            candidate = slugify(raw_slug, fallback="post")
            existing = self._repository.get_post_by_slug(candidate)
            if existing and existing.id != exclude_id:
                raise BlogValidationError(
                    f"Slug '{candidate}' is already in use by another post."
                )
            return candidate

        base = slugify(title, fallback="post")
        candidate = base
        suffix = 2
        while True:
            existing = self._repository.get_post_by_slug(candidate)
            if existing is None or existing.id == exclude_id:
                return candidate
            candidate = f"{base}-{suffix}"
            suffix += 1

    def _parse_published_at(self, raw_dt: str | None) -> datetime | None:
        cleaned = (raw_dt or "").strip()
        if not cleaned:
            return None
        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise BlogValidationError(
                "Invalid publication date format. Use YYYY-MM-DDTHH:MM."
            ) from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=JAKARTA_TZ)
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)

    def _resolve_tags(self, tag_ids: list[int], new_tags_raw: str) -> list[Tag]:
        tags = list(self._repository.get_tags_by_ids(tag_ids))
        existing_ids = {t.id for t in tags}

        for raw_name in (new_tags_raw or "").split(","):
            name = raw_name.strip()
            if not name:
                continue
            tag_slug = slugify(name, fallback="tag")
            tag = self._repository.get_tag_by_slug(tag_slug)
            if tag is None:
                tag = self._repository.create_tag(Tag(name=name[:80], slug=tag_slug[:100]))
            if tag.id not in existing_ids:
                tags.append(tag)
                existing_ids.add(tag.id)

        return tags

    def _validate_post_payload(
        self,
        title: str,
        content: str,
        status: str,
    ) -> None:
        if not title:
            raise BlogValidationError("Post title is required.")
        if status not in BlogPost.VALID_STATUSES:
            raise BlogValidationError("Invalid post status.")
        if status == BlogPost.STATUS_PUBLISHED and not strip_html(content).strip():
            raise BlogValidationError("Published posts must contain body content.")

    def create_post(
        self,
        data: dict[str, str],
        tag_ids: list[int],
        cover_file: FileStorage | None,
        upload_root: Path,
        max_bytes: int,
    ) -> BlogPost:
        title = (data.get("title") or "").strip()
        status = (data.get("status") or BlogPost.STATUS_DRAFT).strip().lower()
        content = sanitize_html(data.get("content") or "")
        self._validate_post_payload(title, content, status)

        slug = self._resolve_unique_post_slug(title, data.get("slug"))
        excerpt = (data.get("excerpt") or "").strip()[:400]
        if not excerpt and content:
            excerpt = strip_html(content).strip()[:240]

        category_id = None
        raw_cat = (data.get("category_id") or "").strip()
        if raw_cat.isdigit():
            category = self._repository.get_category_by_id(int(raw_cat))
            if category is None:
                raise BlogValidationError("Selected category does not exist.")
            category_id = category.id

        published_at = self._parse_published_at(data.get("published_at"))
        if status == BlogPost.STATUS_PUBLISHED and published_at is None:
            published_at = utcnow()

        cover_path = None
        if cover_file and cover_file.filename:
            asset = self._media_service.upload_image(
                file_storage=cover_file,
                folder="blog",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=title,
            )
            cover_path = asset.relative_path

        tags = self._resolve_tags(tag_ids, data.get("new_tags") or "")

        post = BlogPost(
            title=title[:220],
            slug=slug[:240],
            excerpt=excerpt,
            content=content,
            cover_image=cover_path,
            category_id=category_id,
            seo_title=(data.get("seo_title") or "").strip()[:220] or None,
            seo_description=(data.get("seo_description") or "").strip()[:320] or None,
            is_featured=data.get("is_featured") == "1",
            status=status,
            published_at=published_at,
            tags=tags,
        )
        return self._repository.create_post(post)

    def update_post(
        self,
        post_id: int,
        data: dict[str, str],
        tag_ids: list[int],
        cover_file: FileStorage | None,
        remove_cover: bool,
        upload_root: Path,
        static_root: Path,
        max_bytes: int,
    ) -> BlogPost:
        post = self._repository.get_post_by_id(post_id)
        if post is None:
            raise BlogValidationError("Blog post not found.")

        title = (data.get("title") or "").strip()
        status = (data.get("status") or post.status).strip().lower()
        content = sanitize_html(data.get("content") or "")
        self._validate_post_payload(title, content, status)

        post.title = title[:220]
        post.slug = self._resolve_unique_post_slug(
            title, data.get("slug"), exclude_id=post.id
        )[:240]
        excerpt = (data.get("excerpt") or "").strip()[:400]
        post.excerpt = excerpt or strip_html(content).strip()[:240]
        post.content = content
        post.seo_title = (data.get("seo_title") or "").strip()[:220] or None
        post.seo_description = (data.get("seo_description") or "").strip()[:320] or None
        post.is_featured = data.get("is_featured") == "1"
        post.status = status

        raw_cat = (data.get("category_id") or "").strip()
        if raw_cat.isdigit():
            category = self._repository.get_category_by_id(int(raw_cat))
            if category is None:
                raise BlogValidationError("Selected category does not exist.")
            post.category_id = category.id
        else:
            post.category_id = None

        parsed_pub = self._parse_published_at(data.get("published_at"))
        if parsed_pub is not None:
            post.published_at = parsed_pub
        elif status == BlogPost.STATUS_PUBLISHED and post.published_at is None:
            post.published_at = utcnow()

        post.tags = self._resolve_tags(tag_ids, data.get("new_tags") or "")

        if remove_cover and post.cover_image:
            old_path = post.cover_image
            post.cover_image = None
            self._repository.save_post(post)
            self._media_service.delete_by_path(old_path, static_root)

        if cover_file and cover_file.filename:
            old_path = post.cover_image
            asset = self._media_service.upload_image(
                file_storage=cover_file,
                folder="blog",
                upload_root=upload_root,
                max_bytes=max_bytes,
                alt_text=post.title,
            )
            post.cover_image = asset.relative_path
            self._repository.save_post(post)
            if old_path and old_path != asset.relative_path:
                self._media_service.delete_by_path(old_path, static_root)
            return post

        return self._repository.save_post(post)

    def change_status(self, post_id: int, new_status: str) -> BlogPost:
        post = self._repository.get_post_by_id(post_id)
        if post is None:
            raise BlogValidationError("Blog post not found.")
        self._validate_post_payload(post.title, post.content, new_status)
        post.status = new_status
        if new_status == BlogPost.STATUS_PUBLISHED and post.published_at is None:
            post.published_at = utcnow()
        return self._repository.save_post(post)

    def delete_post(self, post_id: int, static_root: Path) -> None:
        post = self._repository.get_post_by_id(post_id)
        if post is None:
            raise BlogValidationError("Blog post not found.")
        cover_path = post.cover_image
        self._repository.delete_post(post)
        if cover_path:
            self._media_service.delete_by_path(cover_path, static_root)

    # --- Categories ---
    def list_categories(self) -> list[Category]:
        return self._repository.list_categories()

    def create_category(self, name: str, manual_slug: str = "") -> Category:
        cleaned = (name or "").strip()
        if not cleaned:
            raise BlogValidationError("Category name is required.")
        slug = slugify(manual_slug or cleaned, fallback="category")
        if self._repository.get_category_by_slug(slug):
            raise BlogValidationError(f"Category with slug '{slug}' already exists.")
        return self._repository.create_category(Category(name=cleaned[:100], slug=slug[:120]))

    def update_category(
        self, category_id: int, name: str, manual_slug: str = ""
    ) -> Category:
        category = self._repository.get_category_by_id(category_id)
        if category is None:
            raise BlogValidationError("Category not found.")
        cleaned = (name or "").strip()
        if not cleaned:
            raise BlogValidationError("Category name is required.")
        slug = slugify(manual_slug or cleaned, fallback="category")
        existing = self._repository.get_category_by_slug(slug)
        if existing and existing.id != category.id:
            raise BlogValidationError(f"Category slug '{slug}' is already in use.")
        category.name = cleaned[:100]
        category.slug = slug[:120]
        return self._repository.save_category(category)

    def delete_category(self, category_id: int) -> None:
        category = self._repository.get_category_by_id(category_id)
        if category is None:
            raise BlogValidationError("Category not found.")
        self._repository.delete_category(category)

    # --- Tags ---
    def list_tags(self) -> list[Tag]:
        return self._repository.list_tags()

    def create_tag(self, name: str, manual_slug: str = "") -> Tag:
        cleaned = (name or "").strip()
        if not cleaned:
            raise BlogValidationError("Tag name is required.")
        slug = slugify(manual_slug or cleaned, fallback="tag")
        if self._repository.get_tag_by_slug(slug):
            raise BlogValidationError(f"Tag with slug '{slug}' already exists.")
        return self._repository.create_tag(Tag(name=cleaned[:80], slug=slug[:100]))

    def update_tag(self, tag_id: int, name: str, manual_slug: str = "") -> Tag:
        tag = self._repository.get_tag_by_id(tag_id)
        if tag is None:
            raise BlogValidationError("Tag not found.")
        cleaned = (name or "").strip()
        if not cleaned:
            raise BlogValidationError("Tag name is required.")
        slug = slugify(manual_slug or cleaned, fallback="tag")
        existing = self._repository.get_tag_by_slug(slug)
        if existing and existing.id != tag.id:
            raise BlogValidationError(f"Tag slug '{slug}' is already in use.")
        tag.name = cleaned[:80]
        tag.slug = slug[:100]
        return self._repository.save_tag(tag)

    def delete_tag(self, tag_id: int) -> None:
        tag = self._repository.get_tag_by_id(tag_id)
        if tag is None:
            raise BlogValidationError("Tag not found.")
        self._repository.delete_tag(tag)

from modules.admin.profile.model import Profile
from modules.admin.settings.model import SiteSetting
from modules.public.repository import PublicRepository
from utils.text import estimate_reading_time, parse_technologies


class PublicService:
    """Business logic layer for public portfolio pages and SEO metadata."""

    def __init__(self, repository: PublicRepository) -> None:
        self._repository = repository

    def get_profile_or_default(self) -> Profile:
        return self._repository.get_profile() or Profile.default_instance()

    def get_settings_or_default(self) -> SiteSetting:
        return self._repository.get_settings() or SiteSetting.default_instance()

    def get_homepage_context(self) -> dict:
        profile = self.get_profile_or_default()
        projects = self._repository.list_featured_projects(limit=3)
        recent_posts = self._repository.list_recent_published_posts(limit=4)
        social_links = self._repository.list_social_links()

        posts_with_meta = [
            {"post": post, "reading_time": estimate_reading_time(post.content)}
            for post in recent_posts
        ]
        return {
            "profile": profile,
            "projects": projects,
            "recent_posts": posts_with_meta,
            "social_links": social_links,
            "skills": parse_technologies(profile.skills),
        }

    def get_about_context(self) -> dict:
        profile = self.get_profile_or_default()
        return {
            "profile": profile,
            "skills": parse_technologies(profile.skills),
            "interests": parse_technologies(profile.technical_interests),
            "social_links": self._repository.list_social_links(),
        }

    def get_projects_context(self, search: str = "", page: int = 1) -> dict:
        pagination = self._repository.list_published_projects_paginated(
            search=search, page=max(1, page), per_page=9
        )
        return {
            "pagination": pagination,
            "projects": pagination.items,
            "search": search,
        }

    def get_project_detail(self, slug: str) -> dict | None:
        project = self._repository.get_published_project_by_slug(slug)
        if project is None:
            return None
        return {
            "project": project,
            "technologies": parse_technologies(project.technologies),
        }

    def get_blog_list_context(
        self,
        category_slug: str = "",
        tag_slug: str = "",
        search: str = "",
        page: int = 1,
    ) -> dict:
        pagination = self._repository.list_published_posts_paginated(
            category_slug=category_slug,
            tag_slug=tag_slug,
            search=search,
            page=max(1, page),
            per_page=10,
        )
        items = [
            {"post": post, "reading_time": estimate_reading_time(post.content)}
            for post in pagination.items
        ]
        return {
            "pagination": pagination,
            "posts": items,
            "categories": self._repository.list_categories(),
            "tags": self._repository.list_tags(),
            "active_category": category_slug,
            "active_tag": tag_slug,
            "search": search,
        }

    def get_blog_detail(self, slug: str) -> dict | None:
        post = self._repository.get_published_post_by_slug(slug)
        if post is None:
            return None
        related = self._repository.list_related_posts(post, limit=3)
        return {
            "post": post,
            "reading_time": estimate_reading_time(post.content),
            "related_posts": [
                {"post": r, "reading_time": estimate_reading_time(r.content)}
                for r in related
            ],
        }

    def get_contact_context(self) -> dict:
        return {
            "profile": self.get_profile_or_default(),
            "social_links": self._repository.list_social_links(),
        }

    def get_sitemap_entries(self, base_url: str) -> list[dict[str, str]]:
        root = base_url.rstrip("/")
        entries = [
            {"loc": f"{root}/", "lastmod": ""},
            {"loc": f"{root}/about", "lastmod": ""},
            {"loc": f"{root}/projects", "lastmod": ""},
            {"loc": f"{root}/blog", "lastmod": ""},
            {"loc": f"{root}/contact", "lastmod": ""},
        ]
        for project in self._repository.list_all_published_projects():
            entries.append(
                {
                    "loc": f"{root}/projects/{project.slug}",
                    "lastmod": project.updated_at.strftime("%Y-%m-%d")
                    if project.updated_at
                    else "",
                }
            )
        for post in self._repository.list_all_published_posts():
            dt = post.updated_at or post.published_at
            entries.append(
                {
                    "loc": f"{root}/blog/{post.slug}",
                    "lastmod": dt.strftime("%Y-%m-%d") if dt else "",
                }
            )
        return entries

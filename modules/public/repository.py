from sqlalchemy import or_

from extensions import db
from modules.admin.blog.model import BlogPost, Category, Tag
from modules.admin.profile.model import Profile, SocialLink
from modules.admin.projects.model import Project
from modules.admin.settings.model import SiteSetting


class PublicRepository:
    """Data access layer for published public portfolio content via SQLAlchemy ORM."""

    def get_profile(self) -> Profile | None:
        return db.session.execute(db.select(Profile).limit(1)).scalar_one_or_none()

    def get_settings(self) -> SiteSetting | None:
        return db.session.execute(db.select(SiteSetting).limit(1)).scalar_one_or_none()

    def list_social_links(self) -> list[SocialLink]:
        return list(
            db.session.execute(
                db.select(SocialLink).order_by(SocialLink.display_order.asc(), SocialLink.id.asc())
            ).scalars()
        )

    def list_featured_projects(self, limit: int = 3) -> list[Project]:
        featured = list(
            db.session.execute(
                db.select(Project)
                .filter(Project.is_published.is_(True), Project.is_featured.is_(True))
                .order_by(Project.display_order.asc(), Project.created_at.desc())
                .limit(limit)
            ).scalars()
        )
        if featured:
            return featured
        return list(
            db.session.execute(
                db.select(Project)
                .filter(Project.is_published.is_(True))
                .order_by(Project.display_order.asc(), Project.created_at.desc())
                .limit(limit)
            ).scalars()
        )

    def list_published_projects_paginated(
        self, search: str = "", page: int = 1, per_page: int = 9
    ):
        query = (
            db.select(Project)
            .filter(Project.is_published.is_(True))
            .order_by(Project.display_order.asc(), Project.created_at.desc())
        )
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Project.title.ilike(pattern),
                    Project.short_description.ilike(pattern),
                    Project.technologies.ilike(pattern),
                )
            )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def list_all_published_projects(self) -> list[Project]:
        return list(
            db.session.execute(
                db.select(Project)
                .filter(Project.is_published.is_(True))
                .order_by(Project.display_order.asc(), Project.updated_at.desc())
            ).scalars()
        )

    def get_published_project_by_slug(self, slug: str) -> Project | None:
        return db.session.execute(
            db.select(Project).filter(
                Project.slug == slug, Project.is_published.is_(True)
            )
        ).scalar_one_or_none()

    def list_recent_published_posts(self, limit: int = 4) -> list[BlogPost]:
        return list(
            db.session.execute(
                db.select(BlogPost)
                .filter(BlogPost.status == BlogPost.STATUS_PUBLISHED)
                .order_by(BlogPost.published_at.desc(), BlogPost.created_at.desc())
                .limit(limit)
            ).scalars()
        )

    def list_published_posts_paginated(
        self,
        category_slug: str = "",
        tag_slug: str = "",
        search: str = "",
        page: int = 1,
        per_page: int = 10,
    ):
        query = (
            db.select(BlogPost)
            .filter(BlogPost.status == BlogPost.STATUS_PUBLISHED)
            .order_by(BlogPost.published_at.desc(), BlogPost.created_at.desc())
        )
        if category_slug:
            query = query.join(Category, BlogPost.category_id == Category.id).filter(
                Category.slug == category_slug
            )
        if tag_slug:
            query = query.join(BlogPost.tags).filter(Tag.slug == tag_slug)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    BlogPost.title.ilike(pattern),
                    BlogPost.excerpt.ilike(pattern),
                )
            )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def list_all_published_posts(self) -> list[BlogPost]:
        return list(
            db.session.execute(
                db.select(BlogPost)
                .filter(BlogPost.status == BlogPost.STATUS_PUBLISHED)
                .order_by(BlogPost.published_at.desc(), BlogPost.updated_at.desc())
            ).scalars()
        )

    def get_published_post_by_slug(self, slug: str) -> BlogPost | None:
        return db.session.execute(
            db.select(BlogPost).filter(
                BlogPost.slug == slug,
                BlogPost.status == BlogPost.STATUS_PUBLISHED,
            )
        ).scalar_one_or_none()

    def list_related_posts(self, post: BlogPost, limit: int = 3) -> list[BlogPost]:
        query = (
            db.select(BlogPost)
            .filter(
                BlogPost.status == BlogPost.STATUS_PUBLISHED,
                BlogPost.id != post.id,
            )
            .order_by(BlogPost.published_at.desc())
        )
        if post.category_id:
            same_cat = list(
                db.session.execute(
                    query.filter(BlogPost.category_id == post.category_id).limit(limit)
                ).scalars()
            )
            if same_cat:
                return same_cat
        return list(db.session.execute(query.limit(limit)).scalars())

    def list_categories(self) -> list[Category]:
        return list(
            db.session.execute(db.select(Category).order_by(Category.name.asc())).scalars()
        )

    def list_tags(self) -> list[Tag]:
        return list(db.session.execute(db.select(Tag).order_by(Tag.name.asc())).scalars())

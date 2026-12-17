from sqlalchemy import or_

from extensions import db
from modules.admin.blog.model import BlogPost, Category, Tag


class BlogRepository:
    """Data access layer for BlogPost, Category, and Tag entities."""

    # --- Posts ---
    def get_post_by_id(self, post_id: int) -> BlogPost | None:
        return db.session.get(BlogPost, post_id)

    def get_post_by_slug(self, slug: str) -> BlogPost | None:
        return db.session.execute(
            db.select(BlogPost).filter_by(slug=slug)
        ).scalar_one_or_none()

    def list_posts_paginated(
        self,
        search: str = "",
        status: str = "all",
        category_id: int | None = None,
        page: int = 1,
        per_page: int = 12,
    ):
        query = db.select(BlogPost).order_by(BlogPost.updated_at.desc())
        if status in BlogPost.VALID_STATUSES:
            query = query.filter(BlogPost.status == status)
        if category_id:
            query = query.filter(BlogPost.category_id == category_id)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    BlogPost.title.ilike(pattern),
                    BlogPost.slug.ilike(pattern),
                    BlogPost.excerpt.ilike(pattern),
                )
            )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def count_posts(self, status: str | None = None) -> int:
        query = db.select(db.func.count(BlogPost.id))
        if status in BlogPost.VALID_STATUSES:
            query = query.filter(BlogPost.status == status)
        return db.session.execute(query).scalar_one()

    def recent_posts(self, limit: int = 5) -> list[BlogPost]:
        return list(
            db.session.execute(
                db.select(BlogPost).order_by(BlogPost.updated_at.desc()).limit(limit)
            ).scalars()
        )

    def create_post(self, post: BlogPost) -> BlogPost:
        db.session.add(post)
        db.session.commit()
        return post

    def save_post(self, post: BlogPost) -> BlogPost:
        db.session.commit()
        return post

    def delete_post(self, post: BlogPost) -> None:
        db.session.delete(post)
        db.session.commit()

    # --- Categories ---
    def list_categories(self) -> list[Category]:
        return list(
            db.session.execute(db.select(Category).order_by(Category.name.asc())).scalars()
        )

    def get_category_by_id(self, category_id: int) -> Category | None:
        return db.session.get(Category, category_id)

    def get_category_by_slug(self, slug: str) -> Category | None:
        return db.session.execute(
            db.select(Category).filter_by(slug=slug)
        ).scalar_one_or_none()

    def create_category(self, category: Category) -> Category:
        db.session.add(category)
        db.session.commit()
        return category

    def save_category(self, category: Category) -> Category:
        db.session.commit()
        return category

    def delete_category(self, category: Category) -> None:
        db.session.execute(
            db.update(BlogPost)
            .where(BlogPost.category_id == category.id)
            .values(category_id=None)
        )
        db.session.delete(category)
        db.session.commit()

    # --- Tags ---
    def list_tags(self) -> list[Tag]:
        return list(db.session.execute(db.select(Tag).order_by(Tag.name.asc())).scalars())

    def get_tag_by_id(self, tag_id: int) -> Tag | None:
        return db.session.get(Tag, tag_id)

    def get_tag_by_slug(self, slug: str) -> Tag | None:
        return db.session.execute(db.select(Tag).filter_by(slug=slug)).scalar_one_or_none()

    def get_tags_by_ids(self, tag_ids: list[int]) -> list[Tag]:
        if not tag_ids:
            return []
        return list(
            db.session.execute(db.select(Tag).filter(Tag.id.in_(tag_ids))).scalars()
        )

    def create_tag(self, tag: Tag) -> Tag:
        db.session.add(tag)
        db.session.commit()
        return tag

    def save_tag(self, tag: Tag) -> Tag:
        db.session.commit()
        return tag

    def delete_tag(self, tag: Tag) -> None:
        db.session.delete(tag)
        db.session.commit()

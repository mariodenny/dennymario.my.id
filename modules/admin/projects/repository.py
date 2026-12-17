from sqlalchemy import or_

from extensions import db
from modules.admin.projects.model import Project


class ProjectRepository:
    """Data access layer for Project entities."""

    def get_by_id(self, project_id: int) -> Project | None:
        return db.session.get(Project, project_id)

    def get_by_slug(self, slug: str) -> Project | None:
        return db.session.execute(
            db.select(Project).filter_by(slug=slug)
        ).scalar_one_or_none()

    def list_paginated(
        self,
        search: str = "",
        status: str = "all",
        page: int = 1,
        per_page: int = 12,
    ):
        query = db.select(Project).order_by(
            Project.display_order.asc(), Project.created_at.desc()
        )
        if status == "published":
            query = query.filter(Project.is_published.is_(True))
        elif status == "draft":
            query = query.filter(Project.is_published.is_(False))

        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Project.title.ilike(pattern),
                    Project.slug.ilike(pattern),
                    Project.short_description.ilike(pattern),
                    Project.technologies.ilike(pattern),
                )
            )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def list_all_ordered(self) -> list[Project]:
        return list(
            db.session.execute(
                db.select(Project).order_by(
                    Project.display_order.asc(), Project.id.asc()
                )
            ).scalars()
        )

    def count_all(self) -> int:
        return db.session.execute(db.select(db.func.count(Project.id))).scalar_one()

    def count_published(self) -> int:
        return db.session.execute(
            db.select(db.func.count(Project.id)).filter(Project.is_published.is_(True))
        ).scalar_one()

    def next_display_order(self) -> int:
        current_max = db.session.execute(
            db.select(db.func.max(Project.display_order))
        ).scalar_one()
        return (current_max or 0) + 1

    def create(self, project: Project) -> Project:
        db.session.add(project)
        db.session.commit()
        return project

    def save(self, project: Project) -> Project:
        db.session.commit()
        return project

    def save_all(self) -> None:
        db.session.commit()

    def delete(self, project: Project) -> None:
        db.session.delete(project)
        db.session.commit()

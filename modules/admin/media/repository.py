from sqlalchemy import or_

from extensions import db
from modules.admin.media.model import MediaAsset


class MediaRepository:
    """Data access layer for MediaAsset entities and safe reference cleanup."""

    def get_by_id(self, asset_id: int) -> MediaAsset | None:
        return db.session.get(MediaAsset, asset_id)

    def get_by_relative_path(self, relative_path: str) -> MediaAsset | None:
        return db.session.execute(
            db.select(MediaAsset).filter_by(relative_path=relative_path)
        ).scalar_one_or_none()

    def list_paginated(
        self,
        search: str = "",
        folder: str = "",
        page: int = 1,
        per_page: int = 24,
    ):
        query = db.select(MediaAsset).order_by(MediaAsset.created_at.desc())
        if folder:
            query = query.filter(MediaAsset.folder == folder)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    MediaAsset.filename.ilike(pattern),
                    MediaAsset.original_filename.ilike(pattern),
                    MediaAsset.alt_text.ilike(pattern),
                )
            )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def count(self) -> int:
        return db.session.execute(db.select(db.func.count(MediaAsset.id))).scalar_one()

    def create(self, asset: MediaAsset) -> MediaAsset:
        db.session.add(asset)
        db.session.commit()
        return asset

    def update(self, asset: MediaAsset) -> MediaAsset:
        db.session.commit()
        return asset

    def clear_references_and_delete(self, asset: MediaAsset) -> None:
        from modules.admin.blog.model import BlogPost
        from modules.admin.profile.model import Profile
        from modules.admin.projects.model import Project
        from modules.admin.settings.model import SiteSetting

        path = asset.relative_path
        db.session.execute(
            db.update(Profile).where(Profile.profile_image == path).values(profile_image=None)
        )
        db.session.execute(
            db.update(Profile).where(Profile.hero_image == path).values(hero_image=None)
        )
        db.session.execute(
            db.update(Project).where(Project.cover_image == path).values(cover_image=None)
        )
        db.session.execute(
            db.update(BlogPost).where(BlogPost.cover_image == path).values(cover_image=None)
        )
        db.session.execute(
            db.update(SiteSetting).where(SiteSetting.favicon_path == path).values(favicon_path=None)
        )
        db.session.delete(asset)
        db.session.commit()

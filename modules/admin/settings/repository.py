from extensions import db
from modules.admin.settings.model import SiteSetting


class SiteSettingRepository:
    """Data access layer for SiteSetting."""

    def get_first(self) -> SiteSetting | None:
        return db.session.execute(db.select(SiteSetting).limit(1)).scalar_one_or_none()

    def create(self, setting: SiteSetting) -> SiteSetting:
        db.session.add(setting)
        db.session.commit()
        return setting

    def save(self, setting: SiteSetting) -> SiteSetting:
        db.session.commit()
        return setting

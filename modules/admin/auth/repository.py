from sqlalchemy import or_

from extensions import db
from modules.admin.auth.model import Admin
from utils.text import utcnow


class AdminRepository:
    """Data access layer for Admin entities."""

    def get_by_id(self, admin_id: int) -> Admin | None:
        return db.session.get(Admin, admin_id)

    def get_by_username(self, username: str) -> Admin | None:
        return db.session.execute(
            db.select(Admin).filter_by(username=username)
        ).scalar_one_or_none()

    def get_by_email(self, email: str) -> Admin | None:
        return db.session.execute(
            db.select(Admin).filter_by(email=email)
        ).scalar_one_or_none()

    def get_by_identifier(self, identifier: str) -> Admin | None:
        return db.session.execute(
            db.select(Admin).filter(
                or_(Admin.username == identifier, Admin.email == identifier)
            )
        ).scalar_one_or_none()

    def count(self) -> int:
        return db.session.execute(db.select(db.func.count(Admin.id))).scalar_one()

    def create(self, admin: Admin) -> Admin:
        db.session.add(admin)
        db.session.commit()
        return admin

    def update_last_login(self, admin: Admin) -> Admin:
        admin.last_login = utcnow()
        db.session.commit()
        return admin

from extensions import db
from utils.text import utcnow


class VisitorSession(db.Model):
    __tablename__ = "visitor_sessions"

    id = db.Column(db.Integer, primary_key=True)
    anonymous_session_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    country = db.Column(db.String(80), nullable=True)
    device_type = db.Column(db.String(30), nullable=False, default="desktop", index=True)
    browser = db.Column(db.String(60), nullable=False, default="Unknown")
    referrer = db.Column(db.String(255), nullable=True)
    current_path = db.Column(db.String(255), nullable=False, default="/")
    first_seen_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
    last_seen_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    page_views = db.relationship(
        "PageView",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<VisitorSession {self.anonymous_session_id[:8]}>"


class PageView(db.Model):
    __tablename__ = "page_views"

    id = db.Column(db.Integer, primary_key=True)
    visitor_session_id = db.Column(
        db.Integer,
        db.ForeignKey("visitor_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    path = db.Column(db.String(255), nullable=False, index=True)
    viewed_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    session = db.relationship("VisitorSession", back_populates="page_views")

    def __repr__(self) -> str:
        return f"<PageView {self.path}>"

from extensions import db
from utils.text import utcnow


class SiteSetting(db.Model):
    __tablename__ = "site_settings"

    id = db.Column(db.Integer, primary_key=True)
    website_name = db.Column(db.String(120), nullable=False, default="denny.")
    website_description = db.Column(
        db.String(320),
        nullable=False,
        default="Personal portfolio, engineering projects, and technical notes by Denny Mario.",
    )
    website_url = db.Column(db.String(255), nullable=False, default="https://dennymario.my.id")
    favicon_path = db.Column(db.String(255), nullable=True)
    default_seo_title = db.Column(
        db.String(180),
        nullable=False,
        default="Denny Mario — Software Engineer, Educator, and Maker",
    )
    default_seo_description = db.Column(
        db.String(320),
        nullable=False,
        default="Personal portfolio, selected software and hardware works, and technical notes by Denny Mario.",
    )
    footer_text = db.Column(
        db.String(255),
        nullable=False,
        default="© 2026 Denny Mario · Built with Flask & SQLite.",
    )
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    @classmethod
    def default_instance(cls) -> "SiteSetting":
        return cls(
            website_name="denny.",
            website_description="Personal portfolio, engineering projects, and technical notes by Denny Mario.",
            website_url="https://dennymario.my.id",
            default_seo_title="Denny Mario — Software Engineer, Educator, and Maker",
            default_seo_description="Personal portfolio, selected software and hardware works, and technical notes by Denny Mario.",
            footer_text="© 2026 Denny Mario · Built with Flask & SQLite.",
        )

    def __repr__(self) -> str:
        return f"<SiteSetting {self.website_name}>"

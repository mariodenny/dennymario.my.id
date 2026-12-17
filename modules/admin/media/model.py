from extensions import db
from utils.text import utcnow


class MediaAsset(db.Model):
    __tablename__ = "media_assets"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(180), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    folder = db.Column(db.String(40), nullable=False, index=True)
    relative_path = db.Column(db.String(255), unique=True, nullable=False)
    mime_type = db.Column(db.String(60), nullable=False)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    width = db.Column(db.Integer, nullable=False, default=0)
    height = db.Column(db.Integer, nullable=False, default=0)
    alt_text = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    def __repr__(self) -> str:
        return f"<MediaAsset {self.relative_path}>"

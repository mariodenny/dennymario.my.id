import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    APP_NAME = os.getenv("APP_NAME", "dennymario.my.id")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
    TESTING = False
    APP_HOST = os.getenv("HOST", "127.0.0.1")
    APP_PORT = int(os.getenv("PORT", "5000"))

    # Database
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = INSTANCE_DIR / "dennymario.db"
    SQLALCHEMY_DATABASE_URI = (
        os.getenv("DATABASE_URL") or f"sqlite:///{DATABASE_PATH.as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MIGRATIONS_DIR = str(BASE_DIR / "database" / "migrations")

    # Security & Session
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600 * 4
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(os.getenv("SESSION_LIFETIME_MINUTES", "480"))
    )

    # Auth throttling
    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_LOCKOUT_SECONDS = int(os.getenv("LOGIN_LOCKOUT_SECONDS", "900"))

    # Uploads
    UPLOAD_ROOT = BASE_DIR / "static" / "uploads"
    UPLOAD_DIRS = {
        "profile": UPLOAD_ROOT / "profile",
        "projects": UPLOAD_ROOT / "projects",
        "blog": UPLOAD_ROOT / "blog",
    }
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024

    # Analytics & Timezone
    DISPLAY_TIMEZONE = "Asia/Jakarta"
    ACTIVE_VISITOR_WINDOW_MINUTES = 5
    VISITOR_COOKIE_NAME = "dm_vid"
    VISITOR_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 days

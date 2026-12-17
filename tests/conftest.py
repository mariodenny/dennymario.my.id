from io import BytesIO
from pathlib import Path
import re

from flask_migrate import upgrade as migrate_upgrade
from PIL import Image
import pytest

from app import create_app
from config import Config
from extensions import db
from modules.admin.auth import auth_service


@pytest.fixture()
def app(tmp_path: Path):
    test_db = tmp_path / "test_dennymario.db"
    test_static = tmp_path / "static"
    test_uploads = test_static / "uploads"

    class TestConfig(Config):
        TESTING = True
        DEBUG = False
        SECRET_KEY = "test-secret-key"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{test_db.as_posix()}"
        UPLOAD_ROOT = test_uploads
        UPLOAD_DIRS = {
            "profile": test_uploads / "profile",
            "projects": test_uploads / "projects",
            "blog": test_uploads / "blog",
        }
        LOGIN_MAX_ATTEMPTS = 3
        LOGIN_LOCKOUT_SECONDS = 300
        WTF_CSRF_ENABLED = True

    application = create_app(TestConfig)
    application.static_folder = str(test_static)

    auth_service.reset_throttle()

    with application.app_context():
        migrate_upgrade(directory=application.config["MIGRATIONS_DIR"])
        yield application
        db.session.remove()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_account(app):
    with app.app_context():
        return auth_service.create_admin(
            username="admin_test",
            email="admin@dennymario.my.id",
            password="StrongPassword123!",
            password_confirm="StrongPassword123!",
        )


def extract_csrf_token(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if not match:
        match = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    assert match is not None, "CSRF token not found in HTML response"
    return match.group(1)


def login_admin(client, username: str = "admin_test", password: str = "StrongPassword123!"):
    resp = client.get("/admin/login")
    token = extract_csrf_token(resp.get_data(as_text=True))
    return client.post(
        "/admin/login",
        data={
            "csrf_token": token,
            "identifier": username,
            "password": password,
        },
        follow_redirects=True,
    )


def make_test_image(fmt: str = "PNG", size: tuple[int, int] = (120, 80)) -> BytesIO:
    buf = BytesIO()
    img = Image.new("RGB", size, color=(23, 23, 23))
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf

import hashlib
from urllib.parse import urlparse

import click
from flask import (
    Blueprint,
    Flask,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from extensions import login_manager
from modules.admin.auth.repository import AdminRepository
from modules.admin.auth.service import AuthError, AuthService, AuthThrottledError

auth_bp = Blueprint("admin_auth", __name__, url_prefix="/admin")
auth_service = AuthService(AdminRepository())


@login_manager.user_loader
def load_admin(user_id: str):
    try:
        return auth_service.get_admin_by_id(int(user_id))
    except (TypeError, ValueError):
        return None


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/admin")


def _build_client_key(identifier: str) -> str:
    remote_addr = request.remote_addr or "unknown"
    raw = f"{remote_addr}:{(identifier or '').strip().lower()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def require_admin_auth():
    """Blueprint before_request guard protecting every admin endpoint."""
    if not current_user.is_authenticated:
        return login_manager.unauthorized()
    return None


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    error_message = None
    status_code = 200
    identifier = ""

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "1"
        client_key = _build_client_key(identifier)

        try:
            admin = auth_service.authenticate(
                identifier=identifier,
                password=password,
                client_key=client_key,
                max_attempts=current_app.config["LOGIN_MAX_ATTEMPTS"],
                lockout_seconds=current_app.config["LOGIN_LOCKOUT_SECONDS"],
            )
            session.permanent = True
            login_user(admin, remember=remember)
            current_app.logger.info("Admin login succeeded for username=%s", admin.username)
            flash("Welcome back.", "success")

            next_url = request.args.get("next") or request.form.get("next")
            if _is_safe_next_url(next_url):
                return redirect(next_url)
            return redirect(url_for("admin.dashboard"))
        except AuthThrottledError as exc:
            current_app.logger.warning("Admin login throttled for identifier=%s", identifier)
            error_message = exc.message
            status_code = exc.status_code
        except AuthError as exc:
            current_app.logger.warning("Admin login failed for identifier=%s", identifier)
            error_message = exc.message
            status_code = exc.status_code

    return (
        render_template(
            "admin/auth/login.html",
            error_message=error_message,
            identifier=identifier,
            next_url=request.args.get("next", ""),
        ),
        status_code,
    )


@auth_bp.post("/logout")
@login_required
def logout():
    username = getattr(current_user, "username", "unknown")
    logout_user()
    session.clear()
    current_app.logger.info("Admin logout completed for username=%s", username)
    flash("You have been signed out.", "success")
    return redirect(url_for("admin_auth.login"))


def register_auth_cli(app: Flask) -> None:
    @app.cli.command("create-admin")
    def create_admin_command():
        """Interactively create a private administrator account."""
        username = click.prompt("Username", type=str)
        email = click.prompt("Email", type=str)
        password = click.prompt("Password", hide_input=True, type=str)
        password_confirm = click.prompt("Confirm Password", hide_input=True, type=str)

        try:
            admin = auth_service.create_admin(
                username=username,
                email=email,
                password=password,
                password_confirm=password_confirm,
            )
        except AuthError as exc:
            click.secho(f"Error: {exc.message}", fg="red", err=True)
            raise SystemExit(1)

        click.secho(
            f"Admin account '{admin.username}' ({admin.email}) created successfully.",
            fg="green",
        )

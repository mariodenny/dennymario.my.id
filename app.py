import logging
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from sqlalchemy import text

from config import Config
from extensions import csrf, db, login_manager, migrate
from modules.admin import register_admin_blueprints
from modules.admin.auth import register_auth_cli
from modules.public import public_bp
from modules.public.controller import public_service
from utils.text import (
    format_editorial_date,
    format_file_size,
    format_jakarta_time,
    parse_technologies,
)


def create_app(config_class=Config) -> Flask:
    base_dir = Path(__file__).resolve().parent
    instance_dir = base_dir / "instance"

    app = Flask(
        __name__,
        instance_path=str(instance_dir),
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    _configure_logging(app)
    _ensure_directories(app)
    _init_extensions(app)
    _register_blueprints(app)
    _register_template_helpers(app)
    _register_error_handlers(app)
    _register_health_route(app)
    register_auth_cli(app)

    return app


def _configure_logging(app: Flask) -> None:
    if not app.testing:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )


def _ensure_directories(app: Flask) -> None:
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    for upload_dir in app.config["UPLOAD_DIRS"].values():
        Path(upload_dir).mkdir(parents=True, exist_ok=True)


def _init_extensions(app: Flask) -> None:
    # Ensure all SQLAlchemy models are registered on metadata for Flask-Migrate.
    import modules.admin.analytics.model  # noqa: F401
    import modules.admin.auth.model  # noqa: F401
    import modules.admin.blog.model  # noqa: F401
    import modules.admin.media.model  # noqa: F401
    import modules.admin.profile.model  # noqa: F401
    import modules.admin.projects.model  # noqa: F401
    import modules.admin.settings.model  # noqa: F401

    db.init_app(app)
    migrate.init_app(
        app,
        db,
        directory=app.config["MIGRATIONS_DIR"],
        render_as_batch=True,
    )
    login_manager.init_app(app)
    csrf.init_app(app)


def _register_blueprints(app: Flask) -> None:
    app.register_blueprint(public_bp)
    register_admin_blueprints(app)


def _register_template_helpers(app: Flask) -> None:
    app.jinja_env.filters["jakarta_time"] = format_jakarta_time
    app.jinja_env.filters["editorial_date"] = format_editorial_date
    app.jinja_env.filters["file_size"] = format_file_size
    app.jinja_env.filters["tech_list"] = parse_technologies

    @app.context_processor
    def inject_global_site_context():
        try:
            site_settings = public_service.get_settings_or_default()
            site_profile = public_service.get_profile_or_default()
        except Exception:
            # During initial migrations before tables exist
            from modules.admin.profile.model import Profile
            from modules.admin.settings.model import SiteSetting

            site_settings = SiteSetting.default_instance()
            site_profile = Profile.default_instance()
        return {
            "site_settings": site_settings,
            "site_profile": site_profile,
        }


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def not_found_error(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return render_template("public/errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled application error: %s", error)
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error"}), 500
        return render_template("public/errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        app.logger.warning("CSRF validation failed on %s: %s", request.path, error.description)
        if request.path.startswith("/api/") or request.is_json:
            return jsonify({"error": "CSRF token missing or invalid."}), 400
        return (
            render_template(
                "public/errors/400.html",
                message="Your form session expired or the security token was invalid. Please go back and try again.",
            ),
            400,
        )

    @app.errorhandler(413)
    def file_too_large(_error):
        if request.path.startswith("/api/") or request.is_json:
            return jsonify({"error": "Uploaded file exceeds size limit."}), 413
        return (
            render_template(
                "public/errors/400.html",
                message="Uploaded file exceeds the maximum allowed size limit.",
            ),
            413,
        )


def _register_health_route(app: Flask) -> None:
    @app.get("/health")
    def health_check():
        try:
            db.session.execute(text("SELECT 1"))
            database_status = "connected"
            status_code = 200
            status = "ok"
        except Exception:
            database_status = "disconnected"
            status_code = 503
            status = "error"

        return (
            jsonify(
                {
                    "status": status,
                    "application": app.config["APP_NAME"],
                    "database": database_status,
                }
            ),
            status_code,
        )


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=application.config["APP_HOST"],
        port=application.config["APP_PORT"],
        debug=application.config["DEBUG"],
    )

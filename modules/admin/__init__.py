from flask import Blueprint, Flask, current_app, render_template

from modules.admin.analytics import analytics_bp, analytics_service
from modules.admin.auth import auth_bp, require_admin_auth
from modules.admin.blog import blog_bp
from modules.admin.blog.model import BlogPost
from modules.admin.blog.repository import BlogRepository
from modules.admin.media import media_bp
from modules.admin.media.repository import MediaRepository
from modules.admin.profile import profile_bp, profile_service
from modules.admin.projects import projects_bp
from modules.admin.projects.repository import ProjectRepository
from modules.admin.settings import settings_bp

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_bp.before_request(require_admin_auth)


class AdminDashboardService:
    """Aggregates high-level overview counts across CMS modules."""

    def __init__(self) -> None:
        self._projects_repo = ProjectRepository()
        self._blog_repo = BlogRepository()
        self._media_repo = MediaRepository()

    def get_overview_context(self, active_window_minutes: int = 5) -> dict:
        analytics_30d = analytics_service.get_dashboard_metrics(
            range_key="30d", active_window_minutes=active_window_minutes
        )
        return {
            "total_projects": self._projects_repo.count_all(),
            "published_projects": self._projects_repo.count_published(),
            "total_posts": self._blog_repo.count_posts(),
            "published_posts": self._blog_repo.count_posts(BlogPost.STATUS_PUBLISHED),
            "draft_posts": self._blog_repo.count_posts(BlogPost.STATUS_DRAFT),
            "total_media": self._media_repo.count(),
            "recent_posts": self._blog_repo.recent_posts(limit=5),
            "analytics": analytics_30d,
            "profile": profile_service.get_profile(),
        }


_dashboard_service = AdminDashboardService()


@admin_bp.get("/")
@admin_bp.get("")
def dashboard():
    context = _dashboard_service.get_overview_context(
        active_window_minutes=current_app.config["ACTIVE_VISITOR_WINDOW_MINUTES"]
    )
    return render_template(
        "admin/dashboard/index.html",
        page_title="Overview",
        **context,
    )


def register_admin_blueprints(app: Flask) -> None:
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(blog_bp)
    app.register_blueprint(media_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(settings_bp)


__all__ = [
    "admin_bp",
    "auth_bp",
    "profile_bp",
    "projects_bp",
    "blog_bp",
    "media_bp",
    "analytics_bp",
    "settings_bp",
    "register_admin_blueprints",
]

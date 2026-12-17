from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from modules.admin.auth import require_admin_auth
from modules.admin.media import media_service
from modules.admin.profile.repository import ProfileRepository
from modules.admin.profile.service import ProfileService, ProfileValidationError
from modules.admin.settings.repository import SiteSettingRepository
from modules.admin.settings.service import SettingsValidationError, SiteSettingService
from utils.uploads import UploadValidationError

settings_bp = Blueprint("admin_settings", __name__, url_prefix="/admin/settings")
settings_bp.before_request(require_admin_auth)

settings_service = SiteSettingService(SiteSettingRepository(), media_service)
_profile_service = ProfileService(ProfileRepository(), media_service)


@settings_bp.route("/", methods=["GET", "POST"])
@settings_bp.route("", methods=["GET", "POST"])
def index():
    setting = settings_service.get_settings()
    social_links = _profile_service.list_social_links()

    if request.method == "POST":
        action = request.form.get("action", "save_settings")
        if action == "add_social":
            try:
                _profile_service.add_social_link(
                    platform=request.form.get("platform", ""),
                    url=request.form.get("url", ""),
                    display_order=request.form.get("display_order", 0, type=int),
                )
                flash("Social link added.", "success")
                return redirect(url_for("admin_settings.index"))
            except ProfileValidationError as exc:
                flash(str(exc), "error")
        elif action == "delete_social":
            link_id = request.form.get("link_id", type=int)
            if link_id:
                _profile_service.delete_social_link(link_id)
                flash("Social link removed.", "success")
            return redirect(url_for("admin_settings.index"))
        else:
            try:
                settings_service.update_settings(
                    data=request.form,
                    favicon_file=request.files.get("favicon"),
                    remove_favicon=request.form.get("remove_favicon") == "1",
                    upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                    static_root=Path(current_app.static_folder),
                    max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
                )
                flash("Site settings saved.", "success")
                return redirect(url_for("admin_settings.index"))
            except (SettingsValidationError, UploadValidationError) as exc:
                flash(str(exc), "error")

    return render_template(
        "admin/settings/index.html",
        page_title="Site Settings",
        setting=setting,
        social_links=social_links,
    )

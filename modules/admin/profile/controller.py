from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from modules.admin.auth import require_admin_auth
from modules.admin.media import media_service
from modules.admin.profile.repository import ProfileRepository
from modules.admin.profile.service import ProfileService, ProfileValidationError
from utils.text import sanitize_html
from utils.uploads import UploadValidationError

profile_bp = Blueprint("admin_profile", __name__, url_prefix="/admin/profile")
profile_bp.before_request(require_admin_auth)

profile_service = ProfileService(ProfileRepository(), media_service)


@profile_bp.route("/", methods=["GET", "POST"])
@profile_bp.route("", methods=["GET", "POST"])
def index():
    profile = profile_service.get_profile()
    social_links = profile_service.list_social_links()

    if request.method == "POST":
        action = request.form.get("action", "save_profile")

        if action == "preview":
            preview_data = {
                "full_name": request.form.get("full_name", profile.full_name),
                "professional_title": request.form.get(
                    "professional_title", profile.professional_title
                ),
                "short_bio": request.form.get("short_bio", profile.short_bio),
                "hero_description": request.form.get(
                    "hero_description", profile.hero_description
                ),
                "location": request.form.get("location", profile.location),
                "availability_text": request.form.get(
                    "availability_text", profile.availability_text
                ),
                "hero_cta_text": request.form.get("hero_cta_text", profile.hero_cta_text),
                "hero_cta_url": request.form.get("hero_cta_url", profile.hero_cta_url),
                "about_content": sanitize_html(
                    request.form.get("about_content", profile.about_content)
                ),
                "profile_image": None
                if request.form.get("remove_profile_image") == "1"
                else profile.profile_image,
                "hero_image": None
                if request.form.get("remove_hero_image") == "1"
                else profile.hero_image,
            }
            return render_template(
                "admin/profile/preview.html",
                page_title="Profile & Hero Preview",
                preview=preview_data,
                social_links=social_links,
            )

        try:
            profile_service.update_profile(
                data=request.form,
                profile_image_file=request.files.get("profile_image"),
                hero_image_file=request.files.get("hero_image"),
                remove_profile_image=request.form.get("remove_profile_image") == "1",
                remove_hero_image=request.form.get("remove_hero_image") == "1",
                upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                static_root=Path(current_app.static_folder),
                max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            )
            flash("Profile and hero section updated successfully.", "success")
            return redirect(url_for("admin_profile.index"))
        except (ProfileValidationError, UploadValidationError) as exc:
            flash(str(exc), "error")

    return render_template(
        "admin/profile/index.html",
        page_title="Profile & Hero",
        profile=profile,
        social_links=social_links,
    )


@profile_bp.post("/social/add")
def add_social():
    try:
        profile_service.add_social_link(
            platform=request.form.get("platform", ""),
            url=request.form.get("url", ""),
            display_order=request.form.get("display_order", 0, type=int),
        )
        flash("Social link added.", "success")
    except ProfileValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_profile.index"))


@profile_bp.post("/social/<int:link_id>/update")
def update_social(link_id: int):
    try:
        profile_service.update_social_link(
            link_id=link_id,
            platform=request.form.get("platform", ""),
            url=request.form.get("url", ""),
            display_order=request.form.get("display_order", 0, type=int),
        )
        flash("Social link updated.", "success")
    except ProfileValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_profile.index"))


@profile_bp.post("/social/<int:link_id>/delete")
def delete_social(link_id: int):
    profile_service.delete_social_link(link_id)
    flash("Social link removed.", "success")
    return redirect(url_for("admin_profile.index"))

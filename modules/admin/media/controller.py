from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from modules.admin.auth import require_admin_auth
from modules.admin.media.repository import MediaRepository
from modules.admin.media.service import MediaService
from utils.uploads import UploadValidationError

media_bp = Blueprint("admin_media", __name__, url_prefix="/admin/media")
media_bp.before_request(require_admin_auth)

media_service = MediaService(MediaRepository())


@media_bp.get("/")
@media_bp.get("")
def index():
    search = request.args.get("q", "").strip()
    folder = request.args.get("folder", "").strip()
    page = request.args.get("page", 1, type=int)

    pagination = media_service.list_assets(search=search, folder=folder, page=page)
    return render_template(
        "admin/media/index.html",
        page_title="Media Library",
        pagination=pagination,
        assets=pagination.items,
        search=search,
        folder=folder,
    )


@media_bp.post("/upload")
def upload():
    folder = request.form.get("folder", "blog").strip()
    alt_text = request.form.get("alt_text", "").strip()
    file_storage = request.files.get("image")

    try:
        asset = media_service.upload_image(
            file_storage=file_storage,
            folder=folder,
            upload_root=Path(current_app.config["UPLOAD_ROOT"]),
            max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            alt_text=alt_text,
        )
        flash(f"Image '{asset.filename}' uploaded successfully.", "success")
    except UploadValidationError as exc:
        flash(str(exc), "error")

    return redirect(url_for("admin_media.index", folder=folder))


@media_bp.post("/upload-json")
def upload_json():
    folder = request.form.get("folder", "blog").strip()
    alt_text = request.form.get("alt_text", "").strip()
    file_storage = request.files.get("image")

    try:
        asset = media_service.upload_image(
            file_storage=file_storage,
            folder=folder,
            upload_root=Path(current_app.config["UPLOAD_ROOT"]),
            max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            alt_text=alt_text,
        )
    except UploadValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    return (
        jsonify(
            {
                "id": asset.id,
                "filename": asset.filename,
                "url": url_for("static", filename=asset.relative_path),
                "relative_path": asset.relative_path,
                "alt_text": asset.alt_text,
                "width": asset.width,
                "height": asset.height,
            }
        ),
        201,
    )


@media_bp.post("/<int:asset_id>/alt")
def update_alt(asset_id: int):
    alt_text = request.form.get("alt_text", "")
    try:
        media_service.update_alt_text(asset_id, alt_text)
        flash("Image alt text updated.", "success")
    except UploadValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_media.index"))


@media_bp.post("/<int:asset_id>/delete")
def delete(asset_id: int):
    try:
        media_service.delete_asset(asset_id, Path(current_app.static_folder))
        flash("Image deleted from media library.", "success")
    except UploadValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_media.index"))

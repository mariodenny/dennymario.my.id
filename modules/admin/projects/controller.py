from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from modules.admin.auth import require_admin_auth
from modules.admin.media import media_service
from modules.admin.projects.repository import ProjectRepository
from modules.admin.projects.service import ProjectService, ProjectValidationError
from utils.uploads import UploadValidationError

projects_bp = Blueprint("admin_projects", __name__, url_prefix="/admin/projects")
projects_bp.before_request(require_admin_auth)

project_service = ProjectService(ProjectRepository(), media_service)


@projects_bp.get("/")
@projects_bp.get("")
def index():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip()
    page = request.args.get("page", 1, type=int)

    pagination = project_service.list_projects(search=search, status=status, page=page)
    return render_template(
        "admin/projects/index.html",
        page_title="Projects",
        pagination=pagination,
        projects=pagination.items,
        search=search,
        status=status,
    )


@projects_bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        try:
            project = project_service.create_project(
                data=request.form,
                cover_file=request.files.get("cover_image"),
                upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            )
            flash(f"Project '{project.title}' created.", "success")
            return redirect(url_for("admin_projects.index"))
        except (ProjectValidationError, UploadValidationError) as exc:
            flash(str(exc), "error")
            return render_template(
                "admin/projects/form.html",
                page_title="New Project",
                project=None,
                form_data=request.form,
            )

    return render_template(
        "admin/projects/form.html",
        page_title="New Project",
        project=None,
        form_data={},
    )


@projects_bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
def edit(project_id: int):
    project = project_service.get_project(project_id)
    if project is None:
        abort(404)

    if request.method == "POST":
        try:
            project_service.update_project(
                project_id=project_id,
                data=request.form,
                cover_file=request.files.get("cover_image"),
                remove_cover=request.form.get("remove_cover") == "1",
                upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                static_root=Path(current_app.static_folder),
                max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            )
            flash("Project updated successfully.", "success")
            return redirect(url_for("admin_projects.index"))
        except (ProjectValidationError, UploadValidationError) as exc:
            flash(str(exc), "error")

    return render_template(
        "admin/projects/form.html",
        page_title=f"Edit — {project.title}",
        project=project,
        form_data={},
    )


@projects_bp.post("/<int:project_id>/delete")
def delete(project_id: int):
    try:
        project_service.delete_project(project_id, Path(current_app.static_folder))
        flash("Project deleted.", "success")
    except ProjectValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_projects.index"))


@projects_bp.post("/<int:project_id>/toggle-publish")
def toggle_publish(project_id: int):
    try:
        project = project_service.toggle_publish(project_id)
        label = "published" if project.is_published else "unpublished"
        flash(f"Project '{project.title}' {label}.", "success")
    except ProjectValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_projects.index"))


@projects_bp.post("/<int:project_id>/toggle-featured")
def toggle_featured(project_id: int):
    try:
        project = project_service.toggle_featured(project_id)
        label = "featured" if project.is_featured else "removed from featured"
        flash(f"Project '{project.title}' {label}.", "success")
    except ProjectValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_projects.index"))


@projects_bp.post("/<int:project_id>/reorder")
def reorder(project_id: int):
    direction = request.form.get("direction", "")
    try:
        project_service.move_order(project_id, direction)
        flash("Project order updated.", "success")
    except ProjectValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_projects.index"))

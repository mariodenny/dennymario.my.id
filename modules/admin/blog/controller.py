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
from modules.admin.blog.model import BlogPost
from modules.admin.blog.repository import BlogRepository
from modules.admin.blog.service import BlogService, BlogValidationError
from modules.admin.media import media_service
from utils.text import estimate_reading_time
from utils.uploads import UploadValidationError

blog_bp = Blueprint("admin_blog", __name__, url_prefix="/admin/blog")
blog_bp.before_request(require_admin_auth)

blog_service = BlogService(BlogRepository(), media_service)


def _extract_status_from_submit() -> str:
    submit_action = request.form.get("submit_action", "").strip()
    if submit_action == "save_draft":
        return BlogPost.STATUS_DRAFT
    if submit_action == "publish":
        return BlogPost.STATUS_PUBLISHED
    if submit_action == "archive":
        return BlogPost.STATUS_ARCHIVED
    return request.form.get("status", BlogPost.STATUS_DRAFT)


@blog_bp.get("/")
@blog_bp.get("")
def index():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip()
    category_id = request.args.get("category_id", type=int)
    page = request.args.get("page", 1, type=int)

    pagination = blog_service.list_posts(
        search=search,
        status=status,
        category_id=category_id,
        page=page,
    )
    categories = blog_service.list_categories()
    return render_template(
        "admin/blog/index.html",
        page_title="Blog Posts",
        pagination=pagination,
        posts=pagination.items,
        categories=categories,
        search=search,
        status=status,
        category_id=category_id,
    )


@blog_bp.route("/new", methods=["GET", "POST"])
def create():
    categories = blog_service.list_categories()
    tags = blog_service.list_tags()

    if request.method == "POST":
        form_dict = request.form.to_dict()
        form_dict["status"] = _extract_status_from_submit()
        tag_ids = [int(tid) for tid in request.form.getlist("tag_ids") if tid.isdigit()]

        try:
            post = blog_service.create_post(
                data=form_dict,
                tag_ids=tag_ids,
                cover_file=request.files.get("cover_image"),
                upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            )
            flash(f"Post '{post.title}' saved as {post.status}.", "success")
            if request.form.get("submit_action") == "preview":
                return redirect(url_for("admin_blog.preview", post_id=post.id))
            return redirect(url_for("admin_blog.edit", post_id=post.id))
        except (BlogValidationError, UploadValidationError) as exc:
            flash(str(exc), "error")
            return render_template(
                "admin/blog/editor.html",
                page_title="New Blog Post",
                post=None,
                categories=categories,
                tags=tags,
                selected_tag_ids=set(tag_ids),
                form_data=form_dict,
            )

    return render_template(
        "admin/blog/editor.html",
        page_title="New Blog Post",
        post=None,
        categories=categories,
        tags=tags,
        selected_tag_ids=set(),
        form_data={},
    )


@blog_bp.route("/<int:post_id>/edit", methods=["GET", "POST"])
def edit(post_id: int):
    post = blog_service.get_post(post_id)
    if post is None:
        abort(404)

    categories = blog_service.list_categories()
    tags = blog_service.list_tags()

    if request.method == "POST":
        form_dict = request.form.to_dict()
        form_dict["status"] = _extract_status_from_submit()
        tag_ids = [int(tid) for tid in request.form.getlist("tag_ids") if tid.isdigit()]

        try:
            post = blog_service.update_post(
                post_id=post_id,
                data=form_dict,
                tag_ids=tag_ids,
                cover_file=request.files.get("cover_image"),
                remove_cover=request.form.get("remove_cover") == "1",
                upload_root=Path(current_app.config["UPLOAD_ROOT"]),
                static_root=Path(current_app.static_folder),
                max_bytes=current_app.config["MAX_CONTENT_LENGTH"],
            )
            flash(f"Post '{post.title}' updated ({post.status}).", "success")
            if request.form.get("submit_action") == "preview":
                return redirect(url_for("admin_blog.preview", post_id=post.id))
            return redirect(url_for("admin_blog.edit", post_id=post.id))
        except (BlogValidationError, UploadValidationError) as exc:
            flash(str(exc), "error")

    return render_template(
        "admin/blog/editor.html",
        page_title=f"Edit — {post.title}",
        post=post,
        categories=categories,
        tags=tags,
        selected_tag_ids={t.id for t in post.tags},
        form_data={},
    )


@blog_bp.get("/<int:post_id>/preview")
def preview(post_id: int):
    post = blog_service.get_post(post_id)
    if post is None:
        abort(404)
    return render_template(
        "admin/blog/preview.html",
        page_title=f"Preview — {post.title}",
        post=post,
        reading_time=estimate_reading_time(post.content),
    )


@blog_bp.post("/<int:post_id>/status")
def change_status(post_id: int):
    new_status = request.form.get("status", "").strip().lower()
    try:
        post = blog_service.change_status(post_id, new_status)
        flash(f"Post '{post.title}' status changed to {post.status}.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(request.referrer or url_for("admin_blog.index"))


@blog_bp.post("/<int:post_id>/delete")
def delete(post_id: int):
    try:
        blog_service.delete_post(post_id, Path(current_app.static_folder))
        flash("Blog post deleted.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.index"))


# --- Categories & Tags ---
@blog_bp.get("/taxonomies")
def taxonomies():
    return render_template(
        "admin/blog/taxonomies.html",
        page_title="Categories & Tags",
        categories=blog_service.list_categories(),
        tags=blog_service.list_tags(),
    )


@blog_bp.post("/categories/create")
def create_category():
    try:
        blog_service.create_category(
            name=request.form.get("name", ""),
            manual_slug=request.form.get("slug", ""),
        )
        flash("Category created.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))


@blog_bp.post("/categories/<int:category_id>/update")
def update_category(category_id: int):
    try:
        blog_service.update_category(
            category_id=category_id,
            name=request.form.get("name", ""),
            manual_slug=request.form.get("slug", ""),
        )
        flash("Category updated.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))


@blog_bp.post("/categories/<int:category_id>/delete")
def delete_category(category_id: int):
    try:
        blog_service.delete_category(category_id)
        flash("Category deleted.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))


@blog_bp.post("/tags/create")
def create_tag():
    try:
        blog_service.create_tag(
            name=request.form.get("name", ""),
            manual_slug=request.form.get("slug", ""),
        )
        flash("Tag created.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))


@blog_bp.post("/tags/<int:tag_id>/update")
def update_tag(tag_id: int):
    try:
        blog_service.update_tag(
            tag_id=tag_id,
            name=request.form.get("name", ""),
            manual_slug=request.form.get("slug", ""),
        )
        flash("Tag updated.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))


@blog_bp.post("/tags/<int:tag_id>/delete")
def delete_tag(tag_id: int):
    try:
        blog_service.delete_tag(tag_id)
        flash("Tag deleted.", "success")
    except BlogValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_blog.taxonomies"))

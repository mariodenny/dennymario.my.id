from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    g,
    jsonify,
    render_template,
    request,
)
from flask_login import current_user

from modules.admin.analytics import analytics_service
from modules.public.repository import PublicRepository
from modules.public.service import PublicService

public_bp = Blueprint("public", __name__)
public_service = PublicService(PublicRepository())


def _extract_country_header() -> str | None:
    return (
        request.headers.get("CF-IPCountry")
        or request.headers.get("X-Vercel-IP-Country")
        or request.headers.get("X-Country-Code")
    )


def _track_public_pageview() -> None:
    if current_user.is_authenticated:
        return
    cookie_name = current_app.config["VISITOR_COOKIE_NAME"]
    visitor_id = request.cookies.get(cookie_name)
    token = analytics_service.record_page_view(
        anonymous_session_id=visitor_id,
        path=request.path,
        user_agent=request.headers.get("User-Agent"),
        referrer=request.headers.get("Referer"),
        own_host=request.host,
        country=_extract_country_header(),
    )
    if token:
        g.new_visitor_token = token


@public_bp.after_request
def attach_visitor_cookie(response: Response) -> Response:
    token = getattr(g, "new_visitor_token", None)
    if token:
        response.set_cookie(
            current_app.config["VISITOR_COOKIE_NAME"],
            token,
            max_age=current_app.config["VISITOR_COOKIE_MAX_AGE"],
            httponly=True,
            samesite="Lax",
            secure=current_app.config["SESSION_COOKIE_SECURE"],
        )
    return response


@public_bp.get("/")
def home():
    _track_public_pageview()
    context = public_service.get_homepage_context()
    settings = public_service.get_settings_or_default()
    return render_template(
        "public/home.html",
        seo_title=settings.default_seo_title,
        seo_description=settings.default_seo_description,
        canonical_path="/",
        **context,
    )


@public_bp.get("/about")
def about():
    _track_public_pageview()
    context = public_service.get_about_context()
    profile = context["profile"]
    return render_template(
        "public/about.html",
        seo_title=f"About — {profile.full_name}",
        seo_description=profile.short_bio[:160],
        canonical_path="/about",
        **context,
    )


@public_bp.get("/projects")
def projects_list():
    _track_public_pageview()
    search = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    context = public_service.get_projects_context(search=search, page=page)
    return render_template(
        "public/projects/index.html",
        seo_title="Projects — Selected Works",
        seo_description="Selected software, embedded systems, and technical projects.",
        canonical_path="/projects",
        **context,
    )


@public_bp.get("/projects/<slug>")
def project_detail(slug: str):
    detail = public_service.get_project_detail(slug)
    if detail is None:
        abort(404)
    _track_public_pageview()
    project = detail["project"]
    return render_template(
        "public/projects/detail.html",
        seo_title=f"{project.title} — Projects",
        seo_description=project.short_description[:160],
        canonical_path=f"/projects/{project.slug}",
        og_image=project.cover_image,
        **detail,
    )


@public_bp.get("/blog")
def blog_list():
    _track_public_pageview()
    category_slug = request.args.get("category", "").strip()
    tag_slug = request.args.get("tag", "").strip()
    search = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    context = public_service.get_blog_list_context(
        category_slug=category_slug,
        tag_slug=tag_slug,
        search=search,
        page=page,
    )
    return render_template(
        "public/blog/index.html",
        seo_title="Notes & Technical Writing",
        seo_description="Long-form engineering essays, architecture notes, and technical articles.",
        canonical_path="/blog",
        **context,
    )


@public_bp.get("/blog/<slug>")
def blog_detail(slug: str):
    detail = public_service.get_blog_detail(slug)
    if detail is None:
        abort(404)
    _track_public_pageview()
    post = detail["post"]
    return render_template(
        "public/blog/detail.html",
        seo_title=post.seo_title or f"{post.title} — Notes",
        seo_description=post.seo_description or post.excerpt[:160],
        canonical_path=f"/blog/{post.slug}",
        og_type="article",
        og_image=post.cover_image,
        **detail,
    )


@public_bp.get("/contact")
def contact():
    _track_public_pageview()
    context = public_service.get_contact_context()
    profile = context["profile"]
    return render_template(
        "public/contact.html",
        seo_title=f"Contact — {profile.full_name}",
        seo_description=f"Get in touch with {profile.full_name} for collaborations and inquiries.",
        canonical_path="/contact",
        **context,
    )


@public_bp.post("/api/analytics/heartbeat")
def analytics_heartbeat():
    if current_user.is_authenticated:
        return jsonify({"status": "ignored"}), 200

    payload = request.get_json(silent=True) or {}
    path = payload.get("path") or "/"
    cookie_name = current_app.config["VISITOR_COOKIE_NAME"]
    visitor_id = request.cookies.get(cookie_name)

    token = analytics_service.record_heartbeat(
        anonymous_session_id=visitor_id,
        path=path,
        user_agent=request.headers.get("User-Agent"),
        country=_extract_country_header(),
    )
    if token:
        g.new_visitor_token = token
    return jsonify({"status": "ok"}), 200


@public_bp.get("/sitemap.xml")
def sitemap_xml():
    settings = public_service.get_settings_or_default()
    base_url = settings.website_url or request.url_root.rstrip("/")
    entries = public_service.get_sitemap_entries(base_url)
    xml_body = render_template("public/sitemap.xml", entries=entries)
    return Response(xml_body, mimetype="application/xml; charset=utf-8")


@public_bp.get("/robots.txt")
def robots_txt():
    settings = public_service.get_settings_or_default()
    base_url = (settings.website_url or request.url_root).rstrip("/")
    body = f"User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: {base_url}/sitemap.xml\n"
    return Response(body, mimetype="text/plain; charset=utf-8")

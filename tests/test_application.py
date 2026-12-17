from datetime import timedelta
from io import BytesIO
from pathlib import Path

from extensions import db
from modules.admin.analytics.model import VisitorSession
from modules.admin.blog.model import BlogPost, Category, Tag
from modules.admin.media.model import MediaAsset
from modules.admin.projects.model import Project
from tests.conftest import extract_csrf_token, login_admin, make_test_image
from utils.text import utcnow


# 1. Authentication & Security
def test_unauthorized_admin_access_redirects_to_login(client):
    protected_paths = [
        "/admin",
        "/admin/",
        "/admin/profile",
        "/admin/projects",
        "/admin/blog",
        "/admin/blog/taxonomies",
        "/admin/media",
        "/admin/analytics",
        "/admin/analytics/live",
        "/admin/analytics/history",
        "/admin/settings",
    ]
    for path in protected_paths:
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302, f"Expected 302 for {path}, got {resp.status_code}"
        assert "/admin/login" in resp.headers["Location"]


def test_admin_cli_create_admin(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=["create-admin"],
        input="denny\ndenny@dennymario.my.id\nSecretPass99!\nSecretPass99!\n",
    )
    assert result.exit_code == 0
    assert "created successfully" in result.output


def test_admin_login_logout_and_throttling(client, admin_account):
    login_page = client.get("/admin/login")
    token = extract_csrf_token(login_page.get_data(as_text=True))

    # 3 failed attempts trigger throttle on the 4th (LOGIN_MAX_ATTEMPTS = 3 in test config)
    for _ in range(3):
        resp = client.post(
            "/admin/login",
            data={"csrf_token": token, "identifier": "admin_test", "password": "wrong"},
        )
        assert resp.status_code == 401

    throttled = client.post(
        "/admin/login",
        data={"csrf_token": token, "identifier": "admin_test", "password": "StrongPassword123!"},
    )
    assert throttled.status_code == 429
    assert "Too many failed login attempts" in throttled.get_data(as_text=True)

    # Login with email works cleanly (separate identifier key)
    ok_resp = login_admin(client, username="admin@dennymario.my.id", password="StrongPassword123!")
    assert ok_resp.status_code == 200
    assert "Overview" in ok_resp.get_data(as_text=True)

    # Logout clears session
    logout_token = extract_csrf_token(ok_resp.get_data(as_text=True))
    logout_resp = client.post(
        "/admin/logout",
        data={"csrf_token": logout_token},
        follow_redirects=False,
    )
    assert logout_resp.status_code == 302
    assert "/admin/login" in logout_resp.headers["Location"]

    # Protected route requires login again
    after_logout = client.get("/admin", follow_redirects=False)
    assert after_logout.status_code == 302


# 2. Profile & Hero Updates
def test_profile_update_and_public_reflection(client, admin_account):
    page = login_admin(client)
    profile_page = client.get("/admin/profile")
    token = extract_csrf_token(profile_page.get_data(as_text=True))

    resp = client.post(
        "/admin/profile",
        data={
            "csrf_token": token,
            "action": "save_profile",
            "full_name": "Denny Mario Updated",
            "professional_title": "Systems Engineer & Educator",
            "short_bio": "Building calm, reliable web and hardware systems.",
            "hero_description": "Dynamic description from SQLite.",
            "location": "Bandung, ID",
            "availability_text": "Open for advisory",
            "hero_cta_text": "See Projects",
            "hero_cta_url": "/projects",
            "about_content": "<p>Clean editorial bio.<script>alert(1)</script></p>",
            "teaching_experience": "Flask & SQLite workshops",
            "technical_interests": "Backend, IoT",
            "skills": "Python, Flask, SQLite",
            "contact_email": "contact@dennymario.my.id",
            "profile_image": (make_test_image("PNG"), "portrait.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Profile and hero section updated" in resp.get_data(as_text=True)

    # Add social link
    token = extract_csrf_token(resp.get_data(as_text=True))
    social_resp = client.post(
        "/admin/profile/social/add",
        data={
            "csrf_token": token,
            "platform": "GitHub",
            "url": "https://github.com/dennymario",
            "display_order": "1",
        },
        follow_redirects=True,
    )
    assert social_resp.status_code == 200
    assert "GitHub" in social_resp.get_data(as_text=True)

    # Public pages show updated content and sanitized HTML (no <script>)
    home_html = client.get("/").get_data(as_text=True)
    assert "Denny Mario Updated" in home_html
    assert "Systems Engineer &amp; Educator" in home_html
    assert "<script>" not in home_html

    about_html = client.get("/about").get_data(as_text=True)
    assert "Flask &amp; SQLite workshops" in about_html

    contact_html = client.get("/contact").get_data(as_text=True)
    assert "contact@dennymario.my.id" in contact_html
    assert "https://github.com/dennymario" in contact_html


# 3. Project CRUD & Visibility
def test_project_crud_and_visibility(app, client, admin_account):
    login_admin(client)
    form_page = client.get("/admin/projects/new")
    token = extract_csrf_token(form_page.get_data(as_text=True))

    # Create draft project
    resp = client.post(
        "/admin/projects/new",
        data={
            "csrf_token": token,
            "title": "Harco ISP Platform",
            "short_description": "Subscriber billing and network provisioning.",
            "content": "<p>Built for regional ISPs.</p>",
            "technologies": "Python, Flask, SQLite",
            "project_year": "2026",
            "project_url": "https://harco.example.com",
            "github_url": "https://github.com/dennymario/harco",
            "is_featured": "1",
            "cover_image": (make_test_image("JPEG"), "harco.jpg"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Harco ISP Platform" in resp.get_data(as_text=True)

    with app.app_context():
        project = db.session.execute(db.select(Project)).scalar_one()
        assert project.slug == "harco-isp-platform"
        assert project.is_published is False
        project_id = project.id

    # Draft project is NOT publicly visible
    assert client.get("/projects/harco-isp-platform").status_code == 404
    assert "Harco ISP Platform" not in client.get("/projects").get_data(as_text=True)

    # Publish project
    list_page = client.get("/admin/projects")
    token = extract_csrf_token(list_page.get_data(as_text=True))
    pub_resp = client.post(
        f"/admin/projects/{project_id}/toggle-publish",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert pub_resp.status_code == 200

    # Published project IS publicly visible and in sitemap.xml
    detail_resp = client.get("/projects/harco-isp-platform")
    assert detail_resp.status_code == 200
    assert "Harco ISP Platform" in detail_resp.get_data(as_text=True)
    assert "/projects/harco-isp-platform" in client.get("/sitemap.xml").get_data(as_text=True)

    # Update project
    edit_page = client.get(f"/admin/projects/{project_id}/edit")
    token = extract_csrf_token(edit_page.get_data(as_text=True))
    upd_resp = client.post(
        f"/admin/projects/{project_id}/edit",
        data={
            "csrf_token": token,
            "title": "Harco Platform v2",
            "slug": "harco-v2",
            "short_description": "Updated description.",
            "content": "<p>Updated content.</p>",
            "technologies": "Python, Flask",
            "project_year": "2026",
            "is_published": "1",
        },
        follow_redirects=True,
    )
    assert upd_resp.status_code == 200
    assert client.get("/projects/harco-v2").status_code == 200

    # Delete project
    list_page = client.get("/admin/projects")
    token = extract_csrf_token(list_page.get_data(as_text=True))
    del_resp = client.post(
        f"/admin/projects/{project_id}/delete",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert client.get("/projects/harco-v2").status_code == 404


# 4. Blog CRUD, Categories, Tags, Draft/Published/Archived Visibility
def test_blog_crud_taxonomies_and_visibility(app, client, admin_account):
    login_admin(client)

    # Create category & tag
    tax_page = client.get("/admin/blog/taxonomies")
    token = extract_csrf_token(tax_page.get_data(as_text=True))
    client.post(
        "/admin/blog/categories/create",
        data={"csrf_token": token, "name": "Architecture"},
        follow_redirects=True,
    )
    client.post(
        "/admin/blog/tags/create",
        data={"csrf_token": token, "name": "SQLite"},
        follow_redirects=True,
    )

    with app.app_context():
        cat = db.session.execute(db.select(Category)).scalar_one()
        tag = db.session.execute(db.select(Tag)).scalar_one()
        cat_id, tag_id = cat.id, tag.id

    # Create draft post
    new_page = client.get("/admin/blog/new")
    token = extract_csrf_token(new_page.get_data(as_text=True))
    resp = client.post(
        "/admin/blog/new",
        data={
            "csrf_token": token,
            "title": "Why SQLite Works for Personal CMS",
            "excerpt": "Practical notes on SQLite concurrency and durability.",
            "content": "<h2>Overview</h2><p>SQLite is reliable and fast.</p>",
            "category_id": str(cat_id),
            "tag_ids": [str(tag_id)],
            "submit_action": "save_draft",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200

    with app.app_context():
        post = db.session.execute(db.select(BlogPost)).scalar_one()
        assert post.status == BlogPost.STATUS_DRAFT
        assert post.slug == "why-sqlite-works-for-personal-cms"
        post_id = post.id

    # Draft post is hidden publicly
    assert client.get("/blog/why-sqlite-works-for-personal-cms").status_code == 404
    assert "Why SQLite Works" not in client.get("/blog").get_data(as_text=True)

    # Publish post
    list_page = client.get("/admin/blog")
    token = extract_csrf_token(list_page.get_data(as_text=True))
    client.post(
        f"/admin/blog/{post_id}/status",
        data={"csrf_token": token, "status": "published"},
        follow_redirects=True,
    )

    # Published post appears publicly & supports category/tag filtering
    pub_detail = client.get("/blog/why-sqlite-works-for-personal-cms")
    assert pub_detail.status_code == 200
    assert "SQLite is reliable and fast." in pub_detail.get_data(as_text=True)
    assert "min read" in pub_detail.get_data(as_text=True)

    cat_filtered = client.get("/blog?category=architecture")
    assert "Why SQLite Works for Personal CMS" in cat_filtered.get_data(as_text=True)

    tag_filtered = client.get("/blog?tag=sqlite")
    assert "Why SQLite Works for Personal CMS" in tag_filtered.get_data(as_text=True)

    # Archive post -> must NOT appear publicly or in sitemap
    client.post(
        f"/admin/blog/{post_id}/status",
        data={"csrf_token": token, "status": "archived"},
        follow_redirects=True,
    )
    assert client.get("/blog/why-sqlite-works-for-personal-cms").status_code == 404
    assert "why-sqlite-works-for-personal-cms" not in client.get("/sitemap.xml").get_data(as_text=True)


# 5. Image Upload Validation & Media Library
def test_media_upload_validation_and_safe_delete(app, client, admin_account):
    login_admin(client)
    media_page = client.get("/admin/media")
    token = extract_csrf_token(media_page.get_data(as_text=True))

    # Reject executable/invalid extension
    bad_ext = client.post(
        "/admin/media/upload",
        data={
            "csrf_token": token,
            "folder": "blog",
            "image": (BytesIO(b"<?php echo 'hack'; ?>"), "shell.php"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "Unsupported file format" in bad_ext.get_data(as_text=True)

    # Reject spoofed image content with .jpg extension
    spoofed = client.post(
        "/admin/media/upload",
        data={
            "csrf_token": token,
            "folder": "blog",
            "image": (BytesIO(b"not a real jpeg"), "fake.jpg"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "not a valid image" in spoofed.get_data(as_text=True)

    # Valid WEBP upload succeeds and stores dimensions/metadata
    good = client.post(
        "/admin/media/upload",
        data={
            "csrf_token": token,
            "folder": "blog",
            "alt_text": "Editorial diagram",
            "image": (make_test_image("WEBP", size=(320, 200)), "diagram.webp"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert good.status_code == 200
    assert "uploaded successfully" in good.get_data(as_text=True)

    with app.app_context():
        asset = db.session.execute(db.select(MediaAsset)).scalar_one()
        assert asset.width == 320
        assert asset.height == 200
        assert asset.folder == "blog"
        file_on_disk = Path(app.static_folder) / asset.relative_path
        assert file_on_disk.is_file()
        asset_id = asset.id

    # Delete asset removes both DB row and file on disk
    del_resp = client.post(
        f"/admin/media/{asset_id}/delete",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200
    assert not file_on_disk.exists()


# 6. Analytics, Live Visitors, Visit History & Public Rendering
def test_analytics_tracking_live_visitors_and_history(app, client, admin_account):
    # Public visitor visits homepage and /about (bot should be ignored)
    bot_resp = client.get("/", headers={"User-Agent": "Googlebot/2.1"})
    assert bot_resp.status_code == 200

    human_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0.0.0 Safari/537.36",
        "Referer": "https://news.ycombinator.com/",
        "CF-IPCountry": "ID",
    }
    home_resp = client.get("/", headers=human_headers)
    assert home_resp.status_code == 200
    csrf_pub = extract_csrf_token(home_resp.get_data(as_text=True))

    about_resp = client.get("/about", headers=human_headers)
    assert about_resp.status_code == 200

    # Heartbeat updates active visitor
    hb_resp = client.post(
        "/api/analytics/heartbeat",
        json={"path": "/about"},
        headers={**human_headers, "X-CSRFToken": csrf_pub},
    )
    assert hb_resp.status_code == 200
    assert hb_resp.get_json()["status"] == "ok"

    # Insert an expired session (> 5 min ago) to verify live window filtering
    with app.app_context():
        old_sess = VisitorSession(
            anonymous_session_id="expiredsession123456",
            country="SG",
            device_type="mobile",
            browser="Safari",
            referrer=None,
            current_path="/",
            first_seen_at=utcnow() - timedelta(minutes=20),
            last_seen_at=utcnow() - timedelta(minutes=15),
        )
        db.session.add(old_sess)
        db.session.commit()

    # Login as admin and check analytics (admin visits must not be counted)
    login_admin(client)
    client.get("/", headers=human_headers)  # authenticated admin -> excluded

    overview = client.get("/admin/analytics?range=30d")
    assert overview.status_code == 200
    assert "Traffic Overview" in overview.get_data(as_text=True)

    live_json = client.get("/admin/analytics/live/data")
    assert live_json.status_code == 200
    payload = live_json.get_json()
    assert payload["active_count"] == 1
    assert payload["visitors"][0]["current_path"] == "/about"
    assert payload["visitors"][0]["country"] == "ID"

    history_resp = client.get("/admin/analytics/history?device=desktop")
    assert history_resp.status_code == 200
    assert "/about" in history_resp.get_data(as_text=True)

    csv_resp = client.get("/admin/analytics/history/export.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    csv_text = csv_resp.get_data(as_text=True)
    assert "Timestamp (Asia/Jakarta)" in csv_text
    assert "/about" in csv_text


# 7. Site Settings, SEO & Utility Endpoints
def test_site_settings_update_and_public_rendering(client, admin_account):
    login_admin(client)
    page = client.get("/admin/settings")
    assert page.status_code == 200
    token = extract_csrf_token(page.get_data(as_text=True))

    resp = client.post(
        "/admin/settings",
        data={
            "csrf_token": token,
            "action": "save_settings",
            "website_name": "dennymario.",
            "website_description": "Engineering portfolio and notes.",
            "website_url": "https://dennymario.my.id",
            "default_seo_title": "Denny Mario — Portfolio & Notes",
            "default_seo_description": "Custom SEO description from settings.",
            "footer_text": "© 2026 Denny Mario Custom Footer",
            "favicon": (make_test_image("PNG", size=(32, 32)), "favicon.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Site settings saved" in resp.get_data(as_text=True)

    home_html = client.get("/").get_data(as_text=True)
    assert "Denny Mario — Portfolio &amp; Notes" in home_html
    assert "© 2026 Denny Mario Custom Footer" in home_html
    assert "Custom SEO description from settings." in home_html


def test_public_seo_and_health_endpoints(client):
    assert client.get("/health").status_code == 200
    assert client.get("/robots.txt").status_code == 200
    assert "Disallow: /admin/" in client.get("/robots.txt").get_data(as_text=True)
    assert client.get("/sitemap.xml").status_code == 200
    assert client.get("/non-existent-route").status_code == 404

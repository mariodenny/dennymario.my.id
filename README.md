# dennymario.my.id — Personal Portfolio & Private CMS

A full-stack personal portfolio website and private Content Management System (CMS) built with **Python**, **Flask**, **SQLAlchemy ORM**, **SQLite**, **Flask-Migrate**, **Flask-Login**, **Flask-WTF**, **Jinja2**, **HTML5**, **CSS3**, and **Vanilla JavaScript** using a strict **Controller–Service–Repository–Model** architecture and the **Quiet Monochrome Editorial** visual system.

---

## Project Structure

```text
dennymario.my.id/
├── app.py                        # Flask application factory, error handlers, CLI registration
├── config.py                     # Environment-backed configuration (DB, security, uploads, timezone)
├── extensions.py                 # Shared SQLAlchemy, Migrate, LoginManager, and CSRFProtect instances
├── requirements.txt              # Pinned Python dependencies
├── pytest.ini                    # Pytest configuration
├── .env                          # Local environment variables (not committed)
├── .gitignore
├── database/
│   └── migrations/               # Flask-Migrate / Alembic schema migrations
├── instance/
│   └── dennymario.db             # Single SQLite database for both public & admin
├── modules/
│   ├── admin/
│   │   ├── __init__.py           # Admin Overview dashboard + blueprint registry
│   │   ├── auth/                 # Admin model, login/logout, throttling, `flask create-admin` CLI
│   │   ├── profile/              # Profile & Hero identity + SocialLink management
│   │   ├── projects/             # Project CRUD, publish/feature toggles, reordering
│   │   ├── blog/                 # BlogPost CMS, editorial editor, Categories & Tags
│   │   ├── media/                # Local filesystem Media Library & safe reference cleanup
│   │   ├── analytics/            # First-party Traffic Overview, Live Visitors & Visit History
│   │   └── settings/             # Global Site Settings & SEO defaults
│   └── public/                   # Public portfolio views, SEO sitemap/robots & heartbeat API
├── utils/
│   ├── text.py                   # Slugify, HTML XSS sanitization (Bleach), reading time, Asia/Jakarta formatting
│   └── uploads.py                # Strict image validation (Pillow + extension + MIME + path-traversal guard)
├── templates/
│   ├── admin/                    # Dark-sidebar light-workspace monochrome CMS templates
│   └── public/                   # Quiet Monochrome Editorial public templates + XML sitemap + error pages
├── static/
│   ├── css/{admin,public}/       # Modular CSS3 stylesheets
│   ├── js/{admin,public}/        # Modular Vanilla JS (rich editor toolbar, live polling, heartbeat)
│   └── uploads/{profile,projects,blog}/
└── tests/                        # Automated pytest suite using isolated temporary SQLite DB
```

---

## Installation & Virtual Environment Setup

1. **Clone or open the repository:**

   ```powershell
   cd C:\laragon\www\dennymario.my.id
   ```

2. **Create and activate a virtual environment (if not already present):**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**

   ```powershell
   .\.venv\Scripts\pip.exe install -r requirements.txt
   ```

---

## Environment Configuration

Create or update `.env` in the project root (never commit production credentials):

```ini
APP_NAME=dennymario.my.id
FLASK_APP=app:create_app
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=replace-with-a-strong-random-secret
HOST=127.0.0.1
PORT=5000
MAX_CONTENT_LENGTH_MB=5
SESSION_LIFETIME_MINUTES=480
# Set to 1 in production behind HTTPS
SESSION_COOKIE_SECURE=0
LOGIN_MAX_ATTEMPTS=5
LOGIN_LOCKOUT_SECONDS=900
# Optional override; defaults to instance/dennymario.db
# DATABASE_URL=sqlite:///instance/dennymario.db
```

---

## Database Migrations

Schema changes are managed strictly with **Flask-Migrate / Alembic** (`database/migrations/`):

```powershell
# Apply all migrations to instance/dennymario.db
.\.venv\Scripts\flask.exe --app app:create_app db upgrade

# Check current migration revision
.\.venv\Scripts\flask.exe --app app:create_app db current

# Generate a new migration after modifying SQLAlchemy models
.\.venv\Scripts\flask.exe --app app:create_app db migrate -m "describe schema change"

# Roll back the last migration
.\.venv\Scripts\flask.exe --app app:create_app db downgrade
```

---

## Admin Account Creation

There is **no public registration** and **no hardcoded default admin password**. Provision the first administrator account via CLI:

```powershell
.\.venv\Scripts\flask.exe --app app:create_app create-admin
```

The command interactively prompts for:
- **Username**
- **Email**
- **Password** (minimum 8 characters, hashed via Werkzeug)
- **Confirm Password**

Once created, sign in at `http://127.0.0.1:5000/admin/login`.

---

## Running the Application

Start the development server:

```powershell
# Option 1: Direct Python entrypoint
.\.venv\Scripts\python.exe app.py

# Option 2: Flask CLI
.\.venv\Scripts\flask.exe --app app:create_app run --debug
```

Key URLs:
- **Public Homepage:** `http://127.0.0.1:5000/`
- **About / Projects / Notes / Contact:** `/about`, `/projects`, `/blog`, `/contact`
- **SEO Endpoints:** `/sitemap.xml`, `/robots.txt`
- **Health Check:** `http://127.0.0.1:5000/health`
- **Admin Login:** `http://127.0.0.1:5000/admin/login`
- **Admin Dashboard:** `http://127.0.0.1:5000/admin`

---

## Running Tests

Tests run against an isolated temporary SQLite database and temporary upload directory (`tmp_path`), leaving `instance/dennymario.db` and `static/uploads/` untouched:

```powershell
.\.venv\Scripts\pytest.exe -v
```

Test coverage includes:
- Unauthorized admin access redirects & protected routes
- `flask create-admin` CLI provisioning
- Login, logout, session expiration, and failed-attempt throttling (`429`)
- Profile & Hero updates, social links, HTML XSS sanitization
- Project CRUD, auto-slugs, publish/draft visibility
- Blog CRUD, Categories & Tags, draft/published/archived visibility
- Image upload format/MIME/Pillow validation & safe deletion
- First-party analytics tracking, bot & admin exclusion, live visitor 5-minute window, visit history & CSV export
- Site settings, `sitemap.xml`, `robots.txt`, `/health`, and 404 handling

---

## Upload Storage

Uploaded media files are stored strictly on the local filesystem (never as SQLite BLOBs):
- `static/uploads/profile/` — profile portraits, hero visuals, favicons
- `static/uploads/projects/` — project cover and inline images
- `static/uploads/blog/` — blog post cover and inline images

SQLite stores only relative paths and metadata (`filename`, `mime_type`, `file_size`, `width`, `height`, `alt_text`) in `media_assets`. Only verified `JPG`, `JPEG`, `PNG`, and `WEBP` images are accepted.

---

## Deployment Considerations

1. **Production WSGI Server:** Run behind Gunicorn (Linux) or Waitress (Windows) + Nginx/Caddy reverse proxy instead of Flask's development server.
2. **HTTPS & Cookies:** Set `FLASK_DEBUG=0`, `SESSION_COOKIE_SECURE=1`, and a high-entropy `SECRET_KEY` in `.env`.
3. **Database Backups:** Periodically back up `instance/dennymario.db` (e.g., via SQLite `.backup` API) and `static/uploads/`.
4. **Approximate Country Analytics:** Configure your CDN/reverse proxy (e.g., Cloudflare `CF-IPCountry` or `X-Country-Code`) to pass country codes; raw visitor IP addresses are never stored.
5. **Multi-worker Throttling:** Login attempt throttling is stored in process memory; for multi-worker deployments, consider placing an additional rate limit at the reverse proxy (Nginx/Cloudflare).

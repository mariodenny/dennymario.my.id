# MASTER IMPLEMENTATION TASK
## dennymario.my.id — Personal Portfolio & CMS

You are working on an existing initialized Flask project.

Your task is to complete the entire application into a fully functional personal portfolio website with a private administration dashboard.

This is a real application, not a UI prototype.

All forms, buttons, CRUD operations, authentication, database interactions, uploads, and analytics must work.

IMPORTANT:
- Inspect the existing project before making changes.
- Preserve the existing architecture and directory structure.
- Do not recreate the project from scratch.
- Do not unnecessarily rename or move existing files.
- Reuse the existing initialization and configurations.
- If something is already implemented correctly, keep it.

---

# 1. TECHNOLOGY STACK

Backend:
- Python
- Flask
- Flask-SQLAlchemy
- SQLAlchemy ORM
- Flask-Migrate
- Flask-Login
- Flask-WTF / CSRF protection

Database:
- SQLite

Frontend:
- Jinja2
- HTML5
- CSS3
- Vanilla JavaScript

Architecture:
- Controller
- Service
- Repository
- Model

Storage:
- Local filesystem

Do not introduce:
- React
- Vue
- Next.js
- Redis
- Docker
- Microservices
- Unnecessary frontend frameworks
- Unnecessary abstractions

Use the existing virtual environment.

---

# 2. ARCHITECTURE RULES

Maintain strict separation of responsibilities.

Controller:
- Handle HTTP requests.
- Validate request input.
- Call service methods.
- Return responses or render templates.

Service:
- Handle business logic.
- Perform business validation.
- Coordinate repository operations.
- Must not depend on Flask request context.

Repository:
- Handle all database operations.
- Use SQLAlchemy ORM.
- Handle queries, inserts, updates, and deletes.
- Must not contain business logic.

Model:
- Define database entities and relationships.

Rules:
- Controllers must never execute database queries directly.
- Services must never contain SQL queries.
- Repositories must never render templates.
- Avoid duplicated business logic.
- Use proper error handling.
- Use transactions for operations involving multiple database changes.

---

# 3. AUTHENTICATION & ADMIN SECURITY

This is a critical feature.

Implement a secure admin authentication system.

There must be NO public registration.

The first admin account must be created through a CLI command.

Example:

flask create-admin

The command should interactively request:
- Username
- Email
- Password
- Password confirmation

Authentication features:

1. Admin login.
2. Admin logout.
3. Session management.
4. Login required decorator.
5. Password hashing using Werkzeug security utilities.
6. Login attempt throttling.
7. Session expiration.
8. CSRF protection on forms.
9. Secure session cookie configuration.
10. Authentication error handling.

Security requirements:
- Never store plaintext passwords.
- Never expose admin routes without authentication.
- Protect all admin POST, PUT, PATCH, and DELETE actions.
- Use parameterized ORM operations.
- Validate uploaded files.
- Prevent unauthorized file uploads.
- Do not expose sensitive configuration or secrets.
- Do not commit .env or production credentials.
- Configure secure cookie settings for production HTTPS.
- Do not implement a hardcoded default admin password.

All admin routes must be protected except the login page.

---

# 4. DATABASE MODELS

Create appropriate SQLAlchemy models and relationships.

## Admin
- id
- username
- email
- password_hash
- created_at
- updated_at
- last_login

## Profile
- id
- full_name
- professional_title
- short_bio
- hero_description
- profile_image
- hero_image
- location
- availability_text
- hero_cta_text
- hero_cta_url
- about_content
- updated_at

## SocialLink
- id
- platform
- url
- display_order

## Project
- id
- title
- slug
- short_description
- content
- cover_image
- project_url
- github_url
- technologies
- project_year
- is_featured
- is_published
- display_order
- created_at
- updated_at

## Category
- id
- name
- slug

## BlogPost
- id
- title
- slug
- excerpt
- content
- cover_image
- category_id
- seo_title
- seo_description
- is_featured
- status (draft, published, archived)
- published_at
- created_at
- updated_at

## Tag
- id
- name
- slug

## PostTag
- post_id
- tag_id

## VisitorSession
- id
- anonymous_session_id
- country
- device_type
- browser
- referrer
- first_seen_at
- last_seen_at

## PageView
- id
- visitor_session_id
- path
- viewed_at

Use proper relationships, foreign keys, indexes, unique constraints, and timestamps.

Use database migrations for schema changes.

Do not use create_all() as a replacement for migrations.

---

# 5. PROFILE & HERO MANAGEMENT

Create a complete admin interface to manage homepage identity.

Administrator can edit:

- Full name
- Professional title
- Short introduction
- Hero description
- Profile picture
- Hero image
- Location
- Availability text
- CTA label
- CTA destination
- About section
- Social media links

Requirements:
- Image upload with preview.
- Image replacement.
- Image deletion.
- Form validation.
- Save and cancel actions.
- Preview changes before publishing.

Public homepage must retrieve these values from the database.

Provide sensible default content for initial setup.

---

# 6. PROJECT MANAGEMENT

Implement complete project CRUD.

Features:
- Create project.
- Read project.
- Update project.
- Delete project.
- Publish/unpublish project.
- Feature/unfeature project.
- Reorder projects.
- Search projects.
- Filter by publication status.

Project editor:
- Title
- Slug
- Short description
- Full description
- Cover image
- Technology stack
- Project year
- External project URL
- GitHub URL
- Featured toggle
- Publication status

Requirements:
- Generate slug from title automatically.
- Allow manual slug editing.
- Ensure slug uniqueness.
- Validate required fields.
- Show image previews.

Public visitors must only see published projects.

---

# 7. BLOG CMS

Implement a complete blog management system.

## Blog Management

Features:
- List all posts.
- Create post.
- Edit post.
- Delete post.
- Save draft.
- Publish post.
- Unpublish post.
- Archive post.
- Search posts.
- Filter by category and status.

## Post Editor

Create a clean editorial writing interface.

Fields:
- Title
- Slug
- Excerpt
- Cover image
- Category
- Tags
- Content
- SEO title
- SEO description
- Featured post toggle
- Publication date
- Publication status

Content editor:
- Paragraph
- Heading H1, H2, H3
- Bold
- Italic
- Bullet list
- Numbered list
- Blockquote
- Code block
- Insert image
- Insert link

Use a lightweight editor if necessary. Avoid introducing a large frontend framework.

Requirements:
- Draft saving.
- Preview before publishing.
- Validate publication data.
- Prevent duplicate slugs.
- Display publication dates correctly.
- Only published posts should appear publicly.
- Archived posts must not appear publicly.

## Categories & Tags

Implement:
- Create category.
- Edit category.
- Delete category.
- Create tag.
- Edit tag.
- Delete tag.
- Associate tags with posts.

---

# 8. MEDIA LIBRARY

Implement a local filesystem media manager.

Features:
- Upload images.
- View uploaded images.
- Preview image.
- Search media.
- Display filename.
- Display file size and dimensions.
- Edit alt text.
- Copy image URL.
- Delete image.

Supported formats:
- JPG
- JPEG
- PNG
- WEBP

Security:
- Validate MIME type and file extension.
- Generate safe unique filenames.
- Set upload size limits.
- Prevent path traversal.
- Never allow uploaded executable files.

Organize uploads into:

static/uploads/profile/
static/uploads/projects/
static/uploads/blog/

The database stores file paths and metadata, not image binary data.

When replacing or deleting an image, handle existing file references safely.

---

# 9. WEBSITE ANALYTICS

Implement a first-party analytics system.

The public website must collect anonymous page view events.

Track:
- Unique visitors.
- Page views.
- First visit.
- Last activity.
- Visited URL.
- Referrer.
- Device type.
- Approximate country, only when reliably available.

Do not build invasive tracking.

Privacy requirements:
- Do not use browser fingerprinting.
- Do not store raw IP addresses.
- Use pseudonymous visitor/session identifiers.
- Do not collect personal information.
- Exclude admin traffic.
- Avoid counting automated bot traffic where reasonably identifiable.
- Respect applicable privacy and cookie requirements.

## Analytics Dashboard

Display:
- Total unique visitors.
- Total page views.
- Visitors today.
- Visitors this week.
- Visitors this month.
- Currently active visitors.
- Average session duration.
- Most visited pages.
- Traffic sources.
- Device breakdown.
- New versus returning visitors.

Provide date filters:
- Today
- Last 7 days
- Last 30 days
- Last 90 days
- All time

Charts should use real database data, not hardcoded sample values.

Use a lightweight charting library only if needed.

---

# 10. LIVE VISITORS

Implement live visitor tracking.

Requirements:
- Anonymous session identifier.
- Heartbeat endpoint.
- Heartbeat interval approximately 30–60 seconds.
- Active visitor definition: activity within the last 5 minutes.
- Automatic refresh of admin live visitor data.
- Current page.
- Device type.
- Approximate country, if available.
- Last activity time.

Do not expose sensitive visitor information.

Admin should be able to see the number of currently active visitors and their anonymous activity records.

---

# 11. VISIT HISTORY

Implement visit history.

Display:
- Timestamp
- Anonymous visitor ID
- Visited page
- Device type
- Country
- Referrer

Features:
- Search.
- Date filtering.
- Page filtering.
- Device filtering.
- Pagination.
- CSV export.

Ensure timestamps are handled consistently and displayed in Asia/Jakarta time.

---

# 12. PUBLIC WEBSITE

Implement the complete public portfolio using the existing design direction.

Design identity:

Minimalist Editorial / Quiet Monochrome.

Colors:
- #171717
- #292929
- #777777
- #D9D9D9
- #F5F5F5
- #FFFFFF

Typography:
- Manrope for headings.
- Inter for body.
- JetBrains Mono for technical metadata.

## Homepage

Sections:
1. Navigation.
2. Dark hero section.
3. Profile introduction.
4. Selected projects.
5. About / Engineering background.
6. Recent blog posts.
7. Contact section.
8. Footer.

The homepage must retrieve content dynamically from SQLite.

## About Page

Display:
- Personal introduction.
- Professional background.
- Teaching experience.
- Technical interests.
- Skills and technologies.
- Profile image.

## Projects

Implement:
- Project listing.
- Project detail.
- Project cover image.
- Technology tags.
- External links.

## Blog

Implement:
- Blog listing.
- Blog detail.
- Category filtering.
- Tag filtering.
- Publication date.
- Reading time.
- Related articles.

## Contact

Display configurable contact and social links.

## SEO

Implement:
- Dynamic page titles.
- Meta descriptions.
- Canonical URLs.
- Open Graph metadata.
- Sitemap.xml.
- robots.txt.

Only published content should be indexed.

---

# 13. ADMIN DASHBOARD UI

Follow the existing Stitch designs.

Do not redesign the application into a generic SaaS dashboard.

Maintain the established visual language:

- Dark sidebar.
- Light main workspace.
- Monochrome color palette.
- Thin borders.
- Minimal shadows.
- Clear typography.
- Spacious layouts.

Sidebar:

- Overview
- Profile & Hero
- Projects
- Blog Posts
- Media Library
- Analytics
  - Traffic Overview
  - Live Visitors
  - Visit History
- Categories & Tags
- Site Settings
- View Website
- Logout

All navigation links must work.

Provide:
- Loading states where necessary.
- Empty states.
- Success notifications.
- Error notifications.
- Confirmation dialogs.
- Form validation messages.
- Pagination where necessary.

Make the dashboard responsive.

---

# 14. SITE SETTINGS

Implement editable settings:

- Website name.
- Website description.
- Website URL.
- Favicon.
- Default SEO title.
- Default SEO description.
- Footer text.
- Social media links.

Do not hardcode editable website information throughout templates.

---

# 15. APPLICATION QUALITY

Requirements:

1. All CRUD operations must work.
2. All forms must validate data.
3. All database operations must use the repository layer.
4. Use database migrations.
5. Use proper error handling.
6. Use pagination for large listings.
7. Use reusable Jinja2 templates.
8. Use shared admin base template.
9. Use shared public base template.
10. Avoid duplicated CSS and JavaScript.
11. Add useful logging.
12. Ensure proper HTTP status codes.
13. Protect against CSRF, XSS, and common web vulnerabilities.
14. Do not expose internal errors to public visitors.
15. Handle missing images gracefully.

---

# 16. TESTING

Create tests for:

- Admin authentication.
- Unauthorized admin access.
- Login and logout.
- Project CRUD.
- Blog CRUD.
- Draft and published visibility.
- Profile updates.
- Image upload validation.
- Analytics tracking.
- Live visitor counting.
- Visit history.
- Public page rendering.

Use a separate temporary SQLite database for tests.

Do not use the production database during tests.

Run the tests and fix discovered issues.

---

# 17. DOCUMENTATION

Create README.md documenting:

- Project structure.
- Installation.
- Virtual environment setup.
- Dependency installation.
- Environment configuration.
- Database migrations.
- Admin account creation.
- Running the application.
- Running tests.
- Upload storage.
- Deployment considerations.

Include the exact commands required to get the application running.

---

# 18. EXECUTION STRATEGY

Implement the application in logical phases.

Phase 1: Core architecture and authentication.

Phase 2: Database models and migrations.

Phase 3: Profile, projects, and media management.

Phase 4: Blog CMS.

Phase 5: Public website.

Phase 6: Analytics, live visitors, and visit history.

Phase 7: Site settings, SEO, and polish.

Phase 8: Testing, debugging, and documentation.

After each phase:
- Check the existing implementation.
- Verify database integration.
- Run relevant tests.
- Fix errors before proceeding.

Do not stop after creating UI mockups.

Do not leave important functionality as TODO or placeholder implementations.

Do not claim a feature is complete unless it has been implemented and tested.

If a requirement cannot be implemented, explain why and document the limitation.

## FINAL DELIVERABLE

Deliver a fully functional personal portfolio and private CMS.

At completion, provide:
1. Implemented feature summary.
2. Final directory structure.
3. Database schema summary.
4. Authentication setup instructions.
5. Commands to run the application.
6. Test results.
7. Known limitations.

Start by inspecting the existing repository, then implement the application.

Do not delete or overwrite existing work without a clear technical reason.
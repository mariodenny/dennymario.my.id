# Project Initialization — dennymario.my.id

Initialize the project foundation for a personal portfolio website with a private CMS.

## Technology Stack

- Python
- Flask
- SQLite
- Flask-SQLAlchemy
- SQLAlchemy ORM
- Flask-Migrate
- Jinja2
- HTML, CSS, JavaScript

## Architecture

Use Controller-Service-Repository architecture.

Responsibilities:

**Controller**
- Handle HTTP requests.
- Handle request validation.
- Call service methods.
- Return responses or render templates.

**Service**
- Handle business logic.
- Perform business validation.
- Coordinate repository operations.
- Must not depend on Flask request context.

**Repository**
- Handle all database access.
- Use SQLAlchemy ORM queries.
- Return data to services.
- Must not contain business logic.

**Model**
- Define database entities and relationships.
- Keep models within their respective modules.

## Project Structure

Follow this structure:

- app.py
- config.py
- extensions.py
- requirements.txt
- .env
- database/migrations/
- modules/admin/blog/
- modules/admin/analytics/
- modules/admin/projects/
- modules/admin/profile/
- modules/public/
- templates/admin/
- templates/public/
- static/css/
- static/js/
- static/uploads/
- instance/dennymario.db

Each admin feature module must contain:
- __init__.py
- controller.py
- service.py
- repository.py
- model.py

Public module must contain:
- __init__.py
- controller.py
- service.py
- repository.py

## Database Configuration

- Use SQLite.
- Store the database in instance/dennymario.db.
- Initialize SQLAlchemy through extensions.py.
- Configure Flask-Migrate for schema migrations.
- Do not create a separate database for public and admin.
- Use the same database instance throughout the application.

## Upload Configuration

Use local filesystem storage.

Organize uploaded images into:
- static/uploads/profile/
- static/uploads/projects/
- static/uploads/blog/

Store image paths and metadata in the database, not image binary data.

## Initial Application Requirements

1. Create the directory structure.
2. Initialize Flask application using an application factory.
3. Initialize SQLAlchemy.
4. Initialize Flask-Migrate.
5. Register modular Flask Blueprints.
6. Configure the instance directory and SQLite database.
7. Configure Jinja2 templates and static files.
8. Configure upload directories.
9. Create a public homepage placeholder.
10. Create an admin dashboard placeholder.
11. Create a health-check endpoint.
12. Add requirements.txt and .gitignore.

## Important Restrictions

- Do not implement blog CRUD yet.
- Do not implement analytics tracking yet.
- Do not implement authentication yet.
- Do not create database tables for unfinished features.
- Do not implement frontend pages beyond basic placeholders.
- Do not introduce unnecessary abstractions.
- Do not introduce additional frameworks.
- Do not use raw SQL for ordinary application CRUD.
- Do not use a generic repository framework.

## Deliverables

After initialization, provide:

1. Complete directory tree.
2. Application initialization explanation.
3. Blueprint registration explanation.
4. SQLAlchemy configuration.
5. Database migration commands.
6. Application run instructions.
7. Installed dependencies list.

STOP after project initialization.

Wait for review and approval before implementing any business features.
from extensions import db
from utils.text import utcnow


class PostTag(db.Model):
    __tablename__ = "post_tags"

    post_id = db.Column(
        db.Integer,
        db.ForeignKey("blog_posts.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id = db.Column(
        db.Integer,
        db.ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    )


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)

    posts = db.relationship("BlogPost", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Category {self.slug}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)

    posts = db.relationship(
        "BlogPost",
        secondary="post_tags",
        back_populates="tags",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Tag {self.slug}>"


class BlogPost(db.Model):
    __tablename__ = "blog_posts"

    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_ARCHIVED = "archived"
    VALID_STATUSES = {STATUS_DRAFT, STATUS_PUBLISHED, STATUS_ARCHIVED}

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(220), nullable=False)
    slug = db.Column(db.String(240), unique=True, nullable=False, index=True)
    excerpt = db.Column(db.String(400), nullable=False, default="")
    content = db.Column(db.Text, nullable=False, default="")
    cover_image = db.Column(db.String(255), nullable=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    seo_title = db.Column(db.String(220), nullable=True)
    seo_description = db.Column(db.String(320), nullable=True)
    is_featured = db.Column(db.Boolean, nullable=False, default=False, index=True)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=STATUS_DRAFT,
        index=True,
    )
    published_at = db.Column(db.DateTime, nullable=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    category = db.relationship("Category", back_populates="posts")
    tags = db.relationship(
        "Tag",
        secondary="post_tags",
        back_populates="posts",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<BlogPost {self.slug} ({self.status})>"

from extensions import db
from utils.text import utcnow


class Profile(db.Model):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False, default="Denny Mario")
    professional_title = db.Column(
        db.String(180),
        nullable=False,
        default="Software Engineer, Educator, and Maker.",
    )
    short_bio = db.Column(
        db.Text,
        nullable=False,
        default="I build things with code and curiosity. Exploring software, embedded systems, and practical technology.",
    )
    hero_description = db.Column(
        db.Text,
        nullable=False,
        default="Focused on resilient web applications, practical backend engineering, and hands-on technical education.",
    )
    profile_image = db.Column(db.String(255), nullable=True)
    hero_image = db.Column(db.String(255), nullable=True)
    location = db.Column(db.String(120), nullable=False, default="Jakarta, ID")
    availability_text = db.Column(
        db.String(180),
        nullable=False,
        default="Available for selected collaborations",
    )
    hero_cta_text = db.Column(db.String(80), nullable=False, default="Explore My Work")
    hero_cta_url = db.Column(db.String(255), nullable=False, default="/projects")
    about_content = db.Column(
        db.Text,
        nullable=False,
        default=(
            "<p>I design and build maintainable software systems—from backend services and developer tools "
            "to connected hardware prototypes. My work values clarity, restraint, and long-term reliability.</p>"
        ),
    )
    teaching_experience = db.Column(
        db.Text,
        nullable=False,
        default=(
            "Mentoring junior engineers and students in backend architecture, Python/Flask fundamentals, "
            "relational databases, and practical problem solving."
        ),
    )
    technical_interests = db.Column(
        db.Text,
        nullable=False,
        default="Backend Systems, SQLite & Relational Modeling, Embedded Devices, Technical Writing, Calm Web Interfaces",
    )
    skills = db.Column(
        db.Text,
        nullable=False,
        default="Python, Flask, SQLAlchemy, SQLite, PostgreSQL, HTML5, CSS3, JavaScript, Linux, Networking",
    )
    contact_email = db.Column(db.String(160), nullable=False, default="hello@dennymario.my.id")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    @classmethod
    def default_instance(cls) -> "Profile":
        return cls(
            full_name="Denny Mario",
            professional_title="Software Engineer, Educator, and Maker.",
            short_bio="I build things with code and curiosity. Exploring software, embedded systems, and practical technology.",
            hero_description="Focused on resilient web applications, practical backend engineering, and hands-on technical education.",
            location="Jakarta, ID",
            availability_text="Available for selected collaborations",
            hero_cta_text="Explore My Work",
            hero_cta_url="/projects",
            about_content=(
                "<p>I design and build maintainable software systems—from backend services and developer tools "
                "to connected hardware prototypes. My work values clarity, restraint, and long-term reliability.</p>"
            ),
            teaching_experience=(
                "Mentoring junior engineers and students in backend architecture, Python/Flask fundamentals, "
                "relational databases, and practical problem solving."
            ),
            technical_interests="Backend Systems, SQLite & Relational Modeling, Embedded Devices, Technical Writing, Calm Web Interfaces",
            skills="Python, Flask, SQLAlchemy, SQLite, PostgreSQL, HTML5, CSS3, JavaScript, Linux, Networking",
            contact_email="hello@dennymario.my.id",
        )

    def __repr__(self) -> str:
        return f"<Profile {self.full_name}>"


class SocialLink(db.Model):
    __tablename__ = "social_links"

    id = db.Column(db.Integer, primary_key=True)
    platform = db.Column(db.String(80), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    display_order = db.Column(db.Integer, nullable=False, default=0, index=True)

    def __repr__(self) -> str:
        return f"<SocialLink {self.platform}>"

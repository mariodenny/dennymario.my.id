from datetime import datetime, timezone
import math
import re
from zoneinfo import ZoneInfo

import bleach

JAKARTA_TZ = ZoneInfo("Asia/Jakarta")

ALLOWED_TAGS = [
    "p",
    "br",
    "hr",
    "h1",
    "h2",
    "h3",
    "h4",
    "strong",
    "b",
    "em",
    "i",
    "u",
    "ul",
    "ol",
    "li",
    "blockquote",
    "pre",
    "code",
    "a",
    "img",
    "figure",
    "figcaption",
]

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "target", "rel"],
    "img": ["src", "alt", "title", "width", "height"],
    "code": ["class"],
    "pre": ["class"],
}

ALLOWED_PROTOCOLS = ["http", "https", "mailto"]


def utcnow() -> datetime:
    """Return naive UTC datetime consistently for SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def slugify(value: str, fallback: str = "item") -> str:
    """Convert text into a URL-safe lowercase slug."""
    text = (value or "").strip().lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text or fallback


def sanitize_html(raw_html: str) -> str:
    """Sanitize rich-text HTML content to prevent XSS while preserving editorial formatting."""
    if not raw_html:
        return ""
    cleaned = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )
    return cleaned


def strip_html(raw_html: str) -> str:
    """Remove all HTML tags to compute reading time or plain-text excerpts."""
    if not raw_html:
        return ""
    return bleach.clean(raw_html, tags=[], strip=True)


def estimate_reading_time(raw_html: str, wpm: int = 200) -> int:
    """Estimate reading time in minutes (minimum 1 minute)."""
    plain = strip_html(raw_html)
    words = len(plain.split())
    return max(1, math.ceil(words / max(wpm, 1)))


def to_jakarta_time(dt: datetime | None) -> datetime | None:
    """Convert stored UTC datetime to Asia/Jakarta timezone."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(JAKARTA_TZ)


def format_jakarta_time(dt: datetime | None, fmt: str = "%Y-%m-%d %H:%M WIB") -> str:
    """Format a UTC datetime string in Asia/Jakarta time."""
    local_dt = to_jakarta_time(dt)
    if local_dt is None:
        return "—"
    return local_dt.strftime(fmt)


def format_editorial_date(dt: datetime | None) -> str:
    """Format date in clean editorial format (e.g., Dec 16, 2026)."""
    local_dt = to_jakarta_time(dt)
    if local_dt is None:
        return "Unpublished"
    return local_dt.strftime("%b %d, %Y")


def parse_technologies(raw_value: str | None) -> list[str]:
    """Split comma-separated technologies into clean trimmed tags."""
    if not raw_value:
        return []
    return [item.strip() for item in raw_value.split(",") if item.strip()]


def format_file_size(size_bytes: int | None) -> str:
    """Format byte size into human-readable string."""
    if not size_bytes or size_bytes < 0:
        return "0 B"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"

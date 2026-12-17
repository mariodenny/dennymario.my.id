from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
from io import StringIO
from urllib.parse import urlparse
import uuid

from modules.admin.analytics.model import PageView, VisitorSession
from modules.admin.analytics.repository import AnalyticsRepository
from utils.text import JAKARTA_TZ, format_jakarta_time, to_jakarta_time, utcnow

BOT_SIGNATURES = (
    "bot",
    "crawler",
    "spider",
    "slurp",
    "curl/",
    "wget/",
    "python-requests",
    "python-urllib",
    "httpclient",
    "headlesschrome",
    "phantomjs",
    "lighthouse",
    "bingpreview",
    "facebookexternalhit",
    "whatsapp",
    "telegrambot",
    "uptime",
    "monitor",
)


class AnalyticsService:
    """Privacy-first first-party analytics, live visitor tracking, and visit history."""

    def __init__(self, repository: AnalyticsRepository) -> None:
        self._repository = repository

    @staticmethod
    def is_bot_user_agent(user_agent: str | None) -> bool:
        ua = (user_agent or "").strip().lower()
        if not ua:
            return False
        return any(sig in ua for sig in BOT_SIGNATURES)

    @staticmethod
    def parse_device_type(user_agent: str | None) -> str:
        ua = (user_agent or "").lower()
        if "ipad" in ua or "tablet" in ua:
            return "tablet"
        if "mobile" in ua or "iphone" in ua or ("android" in ua and "mobile" in ua):
            return "mobile"
        return "desktop"

    @staticmethod
    def parse_browser(user_agent: str | None) -> str:
        ua = (user_agent or "").lower()
        if "edg/" in ua:
            return "Edge"
        if "opr/" in ua or "opera" in ua:
            return "Opera"
        if "chrome/" in ua and "chromium" not in ua:
            return "Chrome"
        if "firefox/" in ua:
            return "Firefox"
        if "safari/" in ua and "chrome/" not in ua:
            return "Safari"
        return "Other"

    @staticmethod
    def normalize_referrer(raw_referrer: str | None, own_host: str = "") -> str | None:
        cleaned = (raw_referrer or "").strip()
        if not cleaned:
            return None
        parsed = urlparse(cleaned)
        host = (parsed.netloc or "").lower()
        if not host or (own_host and host == own_host.lower()):
            return None
        return host[:255]

    @staticmethod
    def normalize_country(raw_country: str | None) -> str | None:
        cleaned = (raw_country or "").strip().upper()
        if not cleaned or cleaned in {"XX", "T1", "UNKNOWN"}:
            return None
        return cleaned[:80]

    @staticmethod
    def normalize_path(raw_path: str | None) -> str:
        cleaned = (raw_path or "/").strip()
        if not cleaned.startswith("/"):
            cleaned = "/" + cleaned
        return cleaned[:255]

    def record_page_view(
        self,
        anonymous_session_id: str | None,
        path: str,
        user_agent: str | None,
        referrer: str | None,
        own_host: str = "",
        country: str | None = None,
    ) -> str | None:
        if self.is_bot_user_agent(user_agent):
            return None

        session_token = (anonymous_session_id or "").strip()
        if not session_token or len(session_token) > 64:
            session_token = uuid.uuid4().hex

        norm_path = self.normalize_path(path)
        now = utcnow()
        device_type = self.parse_device_type(user_agent)
        browser = self.parse_browser(user_agent)
        norm_referrer = self.normalize_referrer(referrer, own_host=own_host)
        norm_country = self.normalize_country(country)

        existing = self._repository.get_session_by_anonymous_id(session_token)
        if existing is None:
            session_obj = VisitorSession(
                anonymous_session_id=session_token,
                country=norm_country,
                device_type=device_type,
                browser=browser,
                referrer=norm_referrer,
                current_path=norm_path,
                first_seen_at=now,
                last_seen_at=now,
            )
            pv = PageView(path=norm_path, viewed_at=now)
            self._repository.create_session_and_pageview(session_obj, pv)
        else:
            existing.last_seen_at = now
            existing.current_path = norm_path
            existing.device_type = device_type
            existing.browser = browser
            if norm_country and not existing.country:
                existing.country = norm_country
            if norm_referrer and not existing.referrer:
                existing.referrer = norm_referrer
            pv = PageView(
                visitor_session_id=existing.id,
                path=norm_path,
                viewed_at=now,
            )
            self._repository.record_pageview_and_touch_session(existing, pv)

        return session_token

    def record_heartbeat(
        self,
        anonymous_session_id: str | None,
        path: str,
        user_agent: str | None,
        country: str | None = None,
    ) -> str | None:
        if self.is_bot_user_agent(user_agent):
            return None

        session_token = (anonymous_session_id or "").strip()
        if not session_token or len(session_token) > 64:
            session_token = uuid.uuid4().hex

        norm_path = self.normalize_path(path)
        now = utcnow()
        existing = self._repository.get_session_by_anonymous_id(session_token)
        if existing is None:
            session_obj = VisitorSession(
                anonymous_session_id=session_token,
                country=self.normalize_country(country),
                device_type=self.parse_device_type(user_agent),
                browser=self.parse_browser(user_agent),
                referrer=None,
                current_path=norm_path,
                first_seen_at=now,
                last_seen_at=now,
            )
            self._repository.create_session_and_pageview(session_obj, None)
        else:
            existing.last_seen_at = now
            existing.current_path = norm_path
            self._repository.save_session(existing)

        return session_token

    @staticmethod
    def _jakarta_start_of_today_utc() -> datetime:
        now_jkt = datetime.now(JAKARTA_TZ)
        start_jkt = now_jkt.replace(hour=0, minute=0, second=0, microsecond=0)
        return start_jkt.astimezone(timezone.utc).replace(tzinfo=None)

    def _resolve_range_start(self, range_key: str) -> datetime | None:
        now = utcnow()
        if range_key == "today":
            return self._jakarta_start_of_today_utc()
        if range_key == "7d":
            return now - timedelta(days=7)
        if range_key == "30d":
            return now - timedelta(days=30)
        if range_key == "90d":
            return now - timedelta(days=90)
        return None

    def get_dashboard_metrics(
        self, range_key: str = "30d", active_window_minutes: int = 5
    ) -> dict:
        valid_range = (
            range_key if range_key in {"today", "7d", "30d", "90d", "all"} else "30d"
        )
        since = self._resolve_range_start(valid_range)
        now = utcnow()
        today_start = self._jakarta_start_of_today_utc()
        week_start = now - timedelta(days=7)
        month_start = now - timedelta(days=30)
        active_since = now - timedelta(minutes=active_window_minutes)

        total_unique = self._repository.count_unique_visitors(since=since)
        total_views = self._repository.count_page_views(since=since)
        visitors_today = self._repository.count_unique_visitors(since=today_start)
        visitors_week = self._repository.count_unique_visitors(since=week_start)
        visitors_month = self._repository.count_unique_visitors(since=month_start)
        active_visitors = self._repository.count_active_sessions(active_since)

        sessions = self._repository.list_sessions_since(since=since)
        durations = [
            max(0.0, (s.last_seen_at - s.first_seen_at).total_seconds())
            for s in sessions
        ]
        avg_duration_seconds = int(sum(durations) / len(durations)) if durations else 0

        # Returning = visited on a later timestamp > 30 mins after first_seen_at or prior to window
        new_visitors = 0
        returning_visitors = 0
        for s in sessions:
            if since is not None and s.first_seen_at < since:
                returning_visitors += 1
            elif (s.last_seen_at - s.first_seen_at) >= timedelta(minutes=30):
                returning_visitors += 1
            else:
                new_visitors += 1

        # Daily page views chart (Asia/Jakarta dates)
        views = self._repository.list_pageviews_since(since=since)
        daily_counts: Counter[str] = Counter()
        for pv in views:
            jkt_dt = to_jakarta_time(pv.viewed_at)
            if jkt_dt is not None:
                daily_counts[jkt_dt.strftime("%Y-%m-%d")] += 1

        chart_days = sorted(daily_counts.items())[-14:]
        max_day_views = max((c for _, c in chart_days), default=1)
        chart_series = [
            {
                "date": day,
                "label": day[5:],
                "views": count,
                "percent": int((count / max_day_views) * 100) if max_day_views else 0,
            }
            for day, count in chart_days
        ]

        devices_raw = self._repository.device_breakdown(since=since)
        total_device_sessions = sum(c for _, c in devices_raw) or 1
        device_breakdown = [
            {
                "device": device,
                "count": count,
                "percent": round((count / total_device_sessions) * 100, 1),
            }
            for device, count in devices_raw
        ]

        return {
            "range_key": valid_range,
            "total_unique_visitors": total_unique,
            "total_page_views": total_views,
            "visitors_today": visitors_today,
            "visitors_week": visitors_week,
            "visitors_month": visitors_month,
            "active_visitors": active_visitors,
            "avg_duration_seconds": avg_duration_seconds,
            "avg_duration_formatted": self._format_duration(avg_duration_seconds),
            "new_visitors": new_visitors,
            "returning_visitors": returning_visitors,
            "top_pages": self._repository.top_pages(since=since, limit=10),
            "traffic_sources": self._repository.traffic_sources(since=since, limit=10),
            "device_breakdown": device_breakdown,
            "chart_series": chart_series,
        }

    @staticmethod
    def _format_duration(seconds: int) -> str:
        if seconds < 60:
            return f"{seconds}s"
        mins, secs = divmod(seconds, 60)
        return f"{mins}m {secs}s"

    def get_live_visitors(self, active_window_minutes: int = 5) -> dict:
        active_since = utcnow() - timedelta(minutes=active_window_minutes)
        sessions = self._repository.list_active_sessions(active_since)
        records = [
            {
                "anonymous_id": s.anonymous_session_id[:12],
                "current_path": s.current_path,
                "device_type": s.device_type,
                "browser": s.browser,
                "country": s.country or "Unknown",
                "last_seen_wib": format_jakarta_time(s.last_seen_at, "%H:%M:%S WIB"),
            }
            for s in sessions
        ]
        return {
            "active_count": len(records),
            "window_minutes": active_window_minutes,
            "updated_at_wib": format_jakarta_time(utcnow(), "%H:%M:%S WIB"),
            "visitors": records,
        }

    def _parse_date_filter(
        self, raw_date: str | None, end_of_day: bool = False
    ) -> datetime | None:
        cleaned = (raw_date or "").strip()
        if not cleaned:
            return None
        try:
            dt = datetime.strptime(cleaned, "%Y-%m-%d").replace(tzinfo=JAKARTA_TZ)
        except ValueError:
            return None
        if end_of_day:
            dt = dt.replace(hour=23, minute=59, second=59)
        return dt.astimezone(timezone.utc).replace(tzinfo=None)

    def get_visit_history(
        self,
        search: str = "",
        date_from_str: str = "",
        date_to_str: str = "",
        path_filter: str = "",
        device_filter: str = "",
        page: int = 1,
        per_page: int = 25,
    ):
        date_from = self._parse_date_filter(date_from_str, end_of_day=False)
        date_to = self._parse_date_filter(date_to_str, end_of_day=True)
        valid_device = (
            device_filter if device_filter in {"desktop", "mobile", "tablet"} else ""
        )
        pagination = self._repository.list_history_paginated(
            search=search,
            date_from=date_from,
            date_to=date_to,
            path_filter=path_filter,
            device_filter=valid_device,
            page=max(1, page),
            per_page=per_page,
        )
        return pagination, self._repository.distinct_paths()

    def export_visit_history_csv(
        self,
        search: str = "",
        date_from_str: str = "",
        date_to_str: str = "",
        path_filter: str = "",
        device_filter: str = "",
    ) -> str:
        date_from = self._parse_date_filter(date_from_str, end_of_day=False)
        date_to = self._parse_date_filter(date_to_str, end_of_day=True)
        valid_device = (
            device_filter if device_filter in {"desktop", "mobile", "tablet"} else ""
        )
        rows = self._repository.list_history_all(
            search=search,
            date_from=date_from,
            date_to=date_to,
            path_filter=path_filter,
            device_filter=valid_device,
        )

        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "Timestamp (Asia/Jakarta)",
                "Anonymous Visitor ID",
                "Visited Page",
                "Device Type",
                "Browser",
                "Country",
                "Referrer",
            ]
        )
        for pv in rows:
            sess = pv.session
            writer.writerow(
                [
                    format_jakarta_time(pv.viewed_at, "%Y-%m-%d %H:%M:%S WIB"),
                    sess.anonymous_session_id[:12],
                    pv.path,
                    sess.device_type,
                    sess.browser,
                    sess.country or "Unknown",
                    sess.referrer or "Direct",
                ]
            )
        return buffer.getvalue()

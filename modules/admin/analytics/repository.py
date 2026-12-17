from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload

from extensions import db
from modules.admin.analytics.model import PageView, VisitorSession


class AnalyticsRepository:
    """Data access layer for VisitorSession and PageView analytics queries."""

    def get_session_by_anonymous_id(
        self, anonymous_session_id: str
    ) -> VisitorSession | None:
        return db.session.execute(
            db.select(VisitorSession).filter_by(anonymous_session_id=anonymous_session_id)
        ).scalar_one_or_none()

    def create_session_and_pageview(
        self, session_obj: VisitorSession, page_view: PageView | None = None
    ) -> VisitorSession:
        db.session.add(session_obj)
        db.session.flush()
        if page_view is not None:
            page_view.visitor_session_id = session_obj.id
            db.session.add(page_view)
        db.session.commit()
        return session_obj

    def record_pageview_and_touch_session(
        self, session_obj: VisitorSession, page_view: PageView
    ) -> PageView:
        db.session.add(page_view)
        db.session.commit()
        return page_view

    def save_session(self, session_obj: VisitorSession) -> VisitorSession:
        db.session.commit()
        return session_obj

    def count_unique_visitors(self, since: datetime | None = None) -> int:
        if since is None:
            return db.session.execute(
                db.select(func.count(VisitorSession.id))
            ).scalar_one()
        return db.session.execute(
            db.select(func.count(func.distinct(PageView.visitor_session_id))).filter(
                PageView.viewed_at >= since
            )
        ).scalar_one()

    def count_page_views(self, since: datetime | None = None) -> int:
        query = db.select(func.count(PageView.id))
        if since is not None:
            query = query.filter(PageView.viewed_at >= since)
        return db.session.execute(query).scalar_one()

    def list_active_sessions(self, active_since: datetime) -> list[VisitorSession]:
        return list(
            db.session.execute(
                db.select(VisitorSession)
                .filter(VisitorSession.last_seen_at >= active_since)
                .order_by(VisitorSession.last_seen_at.desc())
            ).scalars()
        )

    def count_active_sessions(self, active_since: datetime) -> int:
        return db.session.execute(
            db.select(func.count(VisitorSession.id)).filter(
                VisitorSession.last_seen_at >= active_since
            )
        ).scalar_one()

    def list_sessions_since(self, since: datetime | None = None) -> list[VisitorSession]:
        query = db.select(VisitorSession)
        if since is not None:
            query = query.filter(VisitorSession.last_seen_at >= since)
        return list(db.session.execute(query).scalars())

    def list_pageviews_since(self, since: datetime | None = None) -> list[PageView]:
        query = db.select(PageView).order_by(PageView.viewed_at.asc())
        if since is not None:
            query = query.filter(PageView.viewed_at >= since)
        return list(db.session.execute(query).scalars())

    def top_pages(self, since: datetime | None = None, limit: int = 10) -> list[tuple[str, int]]:
        query = db.select(PageView.path, func.count(PageView.id).label("views"))
        if since is not None:
            query = query.filter(PageView.viewed_at >= since)
        query = query.group_by(PageView.path).order_by(func.count(PageView.id).desc()).limit(limit)
        return [(row[0], row[1]) for row in db.session.execute(query).all()]

    def traffic_sources(
        self, since: datetime | None = None, limit: int = 10
    ) -> list[tuple[str, int]]:
        query = db.select(
            func.coalesce(VisitorSession.referrer, "Direct").label("source"),
            func.count(VisitorSession.id).label("visits"),
        )
        if since is not None:
            query = query.filter(VisitorSession.last_seen_at >= since)
        query = (
            query.group_by("source")
            .order_by(func.count(VisitorSession.id).desc())
            .limit(limit)
        )
        return [(row[0] or "Direct", row[1]) for row in db.session.execute(query).all()]

    def device_breakdown(self, since: datetime | None = None) -> list[tuple[str, int]]:
        query = db.select(
            VisitorSession.device_type,
            func.count(VisitorSession.id).label("total"),
        )
        if since is not None:
            query = query.filter(VisitorSession.last_seen_at >= since)
        query = query.group_by(VisitorSession.device_type).order_by(
            func.count(VisitorSession.id).desc()
        )
        return [(row[0], row[1]) for row in db.session.execute(query).all()]

    def distinct_paths(self) -> list[str]:
        rows = db.session.execute(
            db.select(func.distinct(PageView.path)).order_by(PageView.path.asc())
        ).scalars()
        return list(rows)

    def _build_history_query(
        self,
        search: str = "",
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        path_filter: str = "",
        device_filter: str = "",
    ):
        query = (
            db.select(PageView)
            .join(VisitorSession, PageView.visitor_session_id == VisitorSession.id)
            .options(joinedload(PageView.session))
            .order_by(PageView.viewed_at.desc())
        )
        if date_from is not None:
            query = query.filter(PageView.viewed_at >= date_from)
        if date_to is not None:
            query = query.filter(PageView.viewed_at <= date_to)
        if path_filter:
            query = query.filter(PageView.path == path_filter)
        if device_filter:
            query = query.filter(VisitorSession.device_type == device_filter)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    PageView.path.ilike(pattern),
                    VisitorSession.anonymous_session_id.ilike(pattern),
                    VisitorSession.referrer.ilike(pattern),
                    VisitorSession.country.ilike(pattern),
                )
            )
        return query

    def list_history_paginated(
        self,
        search: str = "",
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        path_filter: str = "",
        device_filter: str = "",
        page: int = 1,
        per_page: int = 25,
    ):
        query = self._build_history_query(
            search=search,
            date_from=date_from,
            date_to=date_to,
            path_filter=path_filter,
            device_filter=device_filter,
        )
        return db.paginate(query, page=page, per_page=per_page, error_out=False)

    def list_history_all(
        self,
        search: str = "",
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        path_filter: str = "",
        device_filter: str = "",
        limit: int = 5000,
    ) -> list[PageView]:
        query = self._build_history_query(
            search=search,
            date_from=date_from,
            date_to=date_to,
            path_filter=path_filter,
            device_filter=device_filter,
        ).limit(limit)
        return list(db.session.execute(query).scalars())

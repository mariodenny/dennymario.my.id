from flask import Blueprint, Response, current_app, jsonify, render_template, request

from modules.admin.analytics.repository import AnalyticsRepository
from modules.admin.analytics.service import AnalyticsService
from modules.admin.auth import require_admin_auth

analytics_bp = Blueprint("admin_analytics", __name__, url_prefix="/admin/analytics")
analytics_bp.before_request(require_admin_auth)

analytics_service = AnalyticsService(AnalyticsRepository())


@analytics_bp.get("/")
@analytics_bp.get("")
def overview():
    range_key = request.args.get("range", "30d").strip()
    metrics = analytics_service.get_dashboard_metrics(
        range_key=range_key,
        active_window_minutes=current_app.config["ACTIVE_VISITOR_WINDOW_MINUTES"],
    )
    return render_template(
        "admin/analytics/overview.html",
        page_title="Traffic Overview",
        metrics=metrics,
    )


@analytics_bp.get("/live")
def live():
    live_data = analytics_service.get_live_visitors(
        active_window_minutes=current_app.config["ACTIVE_VISITOR_WINDOW_MINUTES"]
    )
    return render_template(
        "admin/analytics/live.html",
        page_title="Live Visitors",
        live_data=live_data,
    )


@analytics_bp.get("/live/data")
def live_data():
    payload = analytics_service.get_live_visitors(
        active_window_minutes=current_app.config["ACTIVE_VISITOR_WINDOW_MINUTES"]
    )
    return jsonify(payload)


@analytics_bp.get("/history")
def history():
    search = request.args.get("q", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    path_filter = request.args.get("path", "").strip()
    device_filter = request.args.get("device", "").strip()
    page = request.args.get("page", 1, type=int)

    pagination, available_paths = analytics_service.get_visit_history(
        search=search,
        date_from_str=date_from,
        date_to_str=date_to,
        path_filter=path_filter,
        device_filter=device_filter,
        page=page,
    )
    return render_template(
        "admin/analytics/history.html",
        page_title="Visit History",
        pagination=pagination,
        rows=pagination.items,
        available_paths=available_paths,
        search=search,
        date_from=date_from,
        date_to=date_to,
        path_filter=path_filter,
        device_filter=device_filter,
    )


@analytics_bp.get("/history/export.csv")
def export_history_csv():
    csv_content = analytics_service.export_visit_history_csv(
        search=request.args.get("q", "").strip(),
        date_from_str=request.args.get("date_from", "").strip(),
        date_to_str=request.args.get("date_to", "").strip(),
        path_filter=request.args.get("path", "").strip(),
        device_filter=request.args.get("device", "").strip(),
    )
    return Response(
        csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=visit-history.csv"},
    )

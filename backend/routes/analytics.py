from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query

from database import get_supabase
from routes.auth import require_admin
from routes.complaints import ALLOWED_CATEGORIES, ALLOWED_SEVERITIES, ALLOWED_STATUSES

router = APIRouter(tags=["analytics"])

ANALYTICS_DEFAULT_DAYS = 30
ANALYTICS_MAX_DAYS = 365


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 timestamp string into a UTC-aware datetime, or None."""
    if not value or not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def build_analytics_summary(
    rows: list[dict],
    days: int = ANALYTICS_DEFAULT_DAYS,
    now: Optional[datetime] = None,
) -> dict:
    """Compute privacy-safe complaint aggregates over a zero-filled UTC day window."""
    utc_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    today = utc_now.date()
    start_date = today - timedelta(days=days - 1)

    cat_counts = {cat: 0 for cat in ALLOWED_CATEGORIES}
    status_counts = {st: 0 for st in ALLOWED_STATUSES}
    severity_counts = {sev: 0 for sev in ALLOWED_SEVERITIES}
    open_cat_counts = {cat: 0 for cat in ALLOWED_CATEGORIES}
    daily_map = {
        (start_date + timedelta(days=offset)).isoformat(): {"reported": 0, "resolved": 0}
        for offset in range(days)
    }

    resolution_hours: list[float] = []
    email_sent_count = 0
    total_in_window = 0

    for row in rows:
        created_dt = _parse_iso_datetime(row.get("created_at"))
        if created_dt is None:
            continue
        created_date = created_dt.date()
        if created_date < start_date or created_date > today:
            continue

        total_in_window += 1
        cat = row.get("category")
        st = row.get("status")
        sev = row.get("severity")

        if cat in cat_counts:
            cat_counts[cat] += 1
        if st in status_counts:
            status_counts[st] += 1
        if sev in severity_counts:
            severity_counts[sev] += 1
        if st != "Resolved" and cat in open_cat_counts:
            open_cat_counts[cat] += 1

        created_key = created_date.isoformat()
        if created_key in daily_map:
            daily_map[created_key]["reported"] += 1

        email_status = row.get("email_status")
        if isinstance(email_status, dict) and email_status.get("state") == "sent":
            email_sent_count += 1

        if st == "Resolved":
            resolved_dt = _parse_iso_datetime(row.get("resolved_at"))
            if resolved_dt is not None:
                hours = max(0.0, (resolved_dt - created_dt).total_seconds() / 3600.0)
                resolution_hours.append(hours)
                resolved_key = resolved_dt.date().isoformat()
                if resolved_key in daily_map:
                    daily_map[resolved_key]["resolved"] += 1

    avg_resolution_hours = (
        round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None
    )
    email_success_rate = (
        round(email_sent_count / total_in_window, 4) if total_in_window > 0 else None
    )

    top_hotspot_category: Optional[str] = None
    best_open_count = 0
    for cat in ALLOWED_CATEGORIES:
        if open_cat_counts[cat] > best_open_count:
            best_open_count = open_cat_counts[cat]
            top_hotspot_category = cat

    return {
        "by_category": [{"category": cat, "count": cat_counts[cat]} for cat in ALLOWED_CATEGORIES],
        "by_status": [{"status": st, "count": status_counts[st]} for st in ALLOWED_STATUSES],
        "by_severity": [{"severity": sev, "count": severity_counts[sev]} for sev in ALLOWED_SEVERITIES],
        "daily": [
            {
                "date": day_key,
                "reported": counts["reported"],
                "resolved": counts["resolved"],
            }
            for day_key, counts in daily_map.items()
        ],
        "avg_resolution_hours": avg_resolution_hours,
        "email_success_rate": email_success_rate,
        "top_hotspot_category": top_hotspot_category,
    }


@router.get("/analytics")
def get_analytics(
    days: int = Query(ANALYTICS_DEFAULT_DAYS, ge=1, le=ANALYTICS_MAX_DAYS),
    user: dict = Depends(require_admin),
):
    """Return aggregate complaint analytics for administrators without personal data."""
    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)
    cutoff = datetime(start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc)

    sb = get_supabase()
    rows = (
        sb.table("complaints")
        .select("category, status, severity, created_at, resolved_at, email_status")
        .gte("created_at", cutoff.isoformat())
        .execute()
        .data
        or []
    )
    return build_analytics_summary(rows, days=days)

from datetime import datetime, timezone

CATEGORY_BASE_SCORES: dict[str, int] = {
    "Water Leakage": 3,
    "Drainage": 3,
    "Road Damage": 2,
    "Garbage": 1,
    "Streetlight": 1,
}
DEFAULT_BASE_SCORE = 1
VERIFICATION_WEIGHT = 1
DAYS_PENDING_WEIGHT = 1
MEDIUM_THRESHOLD = 2
HIGH_THRESHOLD = 5

SEVERITY_RANK: dict[str, int] = {
    "Low": 0,
    "Medium": 1,
    "High": 2,
}


def compute_severity(category: str, verifications: int, days_pending: int | float) -> str:
    """Compute Low/Medium/High severity from category, verifications, and age."""
    base = CATEGORY_BASE_SCORES.get(category, DEFAULT_BASE_SCORE)
    safe_verifications = max(0, int(verifications))
    safe_days = max(0, int(days_pending))
    score = base + (safe_verifications * VERIFICATION_WEIGHT) + (safe_days * DAYS_PENDING_WEIGHT)

    if score >= HIGH_THRESHOLD:
        return "High"
    if score >= MEDIUM_THRESHOLD:
        return "Medium"
    return "Low"


def days_since(created_at: str | None) -> int:
    """Return non-negative whole days elapsed since an ISO timestamp."""
    if not created_at:
        return 0
    try:
        normalized = created_at.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (datetime.now(timezone.utc) - dt).days)
    except ValueError:
        return 0

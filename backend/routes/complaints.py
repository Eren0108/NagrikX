from datetime import datetime, timedelta, timezone
import json
import time
import uuid
from typing import Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from postgrest.exceptions import APIError
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from database import get_supabase
from routes.auth import get_current_user, require_admin
from services.classifier import classify_image
from services.duplicates import DEFAULT_RADIUS_M, find_nearby_open_complaints
from services.mailer import send_citizen_confirmation_email, send_complaint_email
from services.severity import SEVERITY_RANK, compute_severity, days_since

router = APIRouter(tags=["complaints"])

BUCKET_NAME = "Complaint-image"
ALLOWED_CATEGORIES = (
    "Road Damage",
    "Garbage",
    "Water Leakage",
    "Drainage",
    "Streetlight",
)
ALLOWED_STATUSES = ("Pending", "In Progress", "Resolved")
ALLOWED_SEVERITIES = ("Low", "Medium", "High")
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_SEND_ATTEMPTS = 3
RETRY_DELAYS = (2, 5)
EMAIL_FAILED_MESSAGE = "We could not email the department yet. An administrator can resend it."
HEATMAP_SEVERITY_WEIGHTS = {
    "Low": 0.3,
    "Medium": 0.6,
    "High": 1.0,
}
HEATMAP_DEFAULT_DAYS = 90
HEATMAP_MAX_DAYS = 365
HEATMAP_MAX_POINTS = 2000
MAX_RESOLUTION_NOTE_CHARS = 500
RESOLVED_NOTIFICATION_MESSAGE = "Your complaint was marked resolved."


class ComplaintUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Optional[str] = None
    severity: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in ALLOWED_STATUSES:
            raise ValueError(f"Status must be one of {ALLOWED_STATUSES}")
        return value

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in ALLOWED_SEVERITIES:
            raise ValueError(f"Severity must be one of {ALLOWED_SEVERITIES}")
        return value


class AIPredictionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    confidence: float
    accepted: bool

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if value not in ALLOWED_CATEGORIES:
            raise ValueError(f"Category must be one of {ALLOWED_CATEGORIES}")
        return value

    @field_validator("confidence")
    @classmethod
    def validate_confidence(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return value


async def _validate_image_upload(image: UploadFile) -> tuple[bytes, str]:
    ext = ALLOWED_IMAGE_TYPES.get(image.content_type)
    if not ext:
        raise HTTPException(
            status_code=422,
            detail="Only jpg, png, or webp images are allowed",
        )
    content = await image.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=422, detail="Image must be 5 MB or smaller")
    return content, ext


def _parse_ai_prediction(raw: Optional[str]) -> Optional[dict]:
    if raw is None or not raw.strip():
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="Invalid ai_prediction JSON") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=422, detail="ai_prediction must be a JSON object")
    try:
        validated = AIPredictionPayload.model_validate(parsed)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()[0]["msg"]) from exc
    return validated.model_dump()


def _validate_uuid(complaint_id: str) -> str:
    try:
        return str(uuid.UUID(complaint_id))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found",
        ) from exc


def _attach_verifications(
    sb, rows: list[dict], current_user_email: Optional[str] = None
) -> list[dict]:
    if not rows:
        return rows
    ids = [r["id"] for r in rows]
    ver_res = (
        sb.table("verifications")
        .select("complaint_id, user_email")
        .in_("complaint_id", ids)
        .execute()
    )
    counts: dict[str, int] = {}
    mine: set[str] = set()
    for v in ver_res.data or []:
        cid = v["complaint_id"]
        counts[cid] = counts.get(cid, 0) + 1
        if current_user_email and v.get("user_email") == current_user_email:
            mine.add(cid)
    for row in rows:
        row["verifications"] = counts.get(row["id"], 0)
        row["verified_by_me"] = row["id"] in mine
    return rows


def _build_notification_message(result: dict) -> str:
    department = result.get("department") or "the department"
    if result.get("test_mode"):
        return (
            f"Your complaint for {department} was delivered to the demo test inbox, "
            "not to the real department."
        )
    return f"Your complaint was emailed to {department}."


def _create_email_sent_notification(sb, complaint: dict, result: dict) -> None:
    existing = (
        sb.table("notifications")
        .select("id")
        .eq("complaint_id", complaint["id"])
        .eq("type", "email_sent")
        .limit(1)
        .execute()
    )
    if existing.data:
        return
    sb.table("notifications").insert(
        {
            "user_email": complaint["user_email"],
            "complaint_id": complaint["id"],
            "type": "email_sent",
            "message": _build_notification_message(result),
        }
    ).execute()


def _create_email_failed_notification(sb, complaint: dict) -> None:
    sb.table("notifications").insert(
        {
            "user_email": complaint["user_email"],
            "complaint_id": complaint["id"],
            "type": "email_failed",
            "message": EMAIL_FAILED_MESSAGE,
        }
    ).execute()


def _dispatch_department_email(complaint: dict, base_attempts: int = 0) -> dict:
    result: dict = {}
    for attempt_idx in range(1, MAX_SEND_ATTEMPTS + 1):
        if attempt_idx > 1:
            delay = RETRY_DELAYS[min(attempt_idx - 2, len(RETRY_DELAYS) - 1)]
            if delay > 0:
                time.sleep(delay)
        result = send_complaint_email(complaint, attempts=base_attempts + attempt_idx)
        if result.get("state") == "sent":
            break

    sb = get_supabase()
    sb.table("complaints").update({"email_status": result}).eq("id", complaint["id"]).execute()
    if result.get("state") == "sent":
        _create_email_sent_notification(sb, complaint, result)
        send_citizen_confirmation_email(
            complaint,
            result.get("department") or complaint.get("category", ""),
            bool(result.get("test_mode")),
        )
    else:
        _create_email_failed_notification(sb, complaint)
    return result


@router.post("/classify")
async def classify_complaint_image(
    image: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    content, _ = await _validate_image_upload(image)
    if not content:
        raise HTTPException(status_code=422, detail="Uploaded image is empty")

    result = classify_image(content)
    if not result["installed"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result["error"] or "Classifier model not installed",
        )
    return {
        "category": result["category"],
        "confidence": result["confidence"],
        "label": result["label"],
        "severity_suggestion": result["severity_suggestion"],
    }


@router.post("/complaints", status_code=status.HTTP_201_CREATED)
async def create_complaint(
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    lat: float = Form(...),
    lng: float = Form(...),
    ai_prediction: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    user: dict = Depends(get_current_user),
):
    clean_title = title.strip()
    clean_description = description.strip()
    if not clean_title:
        raise HTTPException(status_code=422, detail="Title is required")
    if not clean_description:
        raise HTTPException(status_code=422, detail="Description is required")
    if category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid category")

    parsed_ai = _parse_ai_prediction(ai_prediction)

    sb = get_supabase()
    image_url: Optional[str] = None

    if image is not None and image.filename:
        content, ext = await _validate_image_upload(image)
        if len(content) > 0:
            storage_path = f"{uuid.uuid4()}{ext}"
            sb.storage.from_(BUCKET_NAME).upload(
                storage_path,
                content,
                file_options={"content-type": image.content_type},
            )
            image_url = sb.storage.from_(BUCKET_NAME).get_public_url(storage_path)

    inserted = (
        sb.table("complaints")
        .insert(
            {
                "title": clean_title,
                "description": clean_description,
                "category": category,
                "lat": lat,
                "lng": lng,
                "image_url": image_url,
                "status": "Pending",
                "severity": compute_severity(category, 0, 0),
                "user_email": user["email"],
                "ai_prediction": parsed_ai,
                "email_status": {"state": "sending"},
            }
        )
        .execute()
    )
    row = inserted.data[0]
    background_tasks.add_task(_dispatch_department_email, row, 0)
    return {"id": row["id"], "email_status": {"state": "sending"}}


@router.get("/complaints")
def list_complaints(user: dict = Depends(get_current_user)):
    sb = get_supabase()
    query = sb.table("complaints").select("*").order("created_at", desc=True)
    if user["role"] != "admin":
        query = query.eq("user_email", user["email"])
    rows = query.execute().data or []
    return _attach_verifications(sb, rows, user["email"])


@router.get("/dashboard/stats")
def dashboard_stats(user: dict = Depends(get_current_user)):
    sb = get_supabase()
    query = sb.table("complaints").select("status")
    if user["role"] != "admin":
        query = query.eq("user_email", user["email"])
    rows = query.execute().data or []
    return {
        "total": len(rows),
        "pending": sum(1 for r in rows if r["status"] == "Pending"),
        "in_progress": sum(1 for r in rows if r["status"] == "In Progress"),
        "resolved": sum(1 for r in rows if r["status"] == "Resolved"),
    }


@router.get("/complaints/community")
def community_feed(
    category: Optional[str] = Query(None),
    min_lat: Optional[float] = Query(None),
    max_lat: Optional[float] = Query(None),
    min_lng: Optional[float] = Query(None),
    max_lng: Optional[float] = Query(None),
    user: dict = Depends(get_current_user),
):
    if category is not None and category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid category")

    sb = get_supabase()
    query = (
        sb.table("complaints")
        .select(
            "id, title, category, lat, lng, status, severity, created_at, image_url, "
            "resolution_image_url, resolution_note, resolved_at, user_email"
        )
        .neq("status", "Resolved")
        .order("created_at", desc=True)
        .limit(100)
    )
    if category is not None:
        query = query.eq("category", category)
    if min_lat is not None:
        query = query.gte("lat", min_lat)
    if max_lat is not None:
        query = query.lte("lat", max_lat)
    if min_lng is not None:
        query = query.gte("lng", min_lng)
    if max_lng is not None:
        query = query.lte("lng", max_lng)

    rows = _attach_verifications(sb, query.execute().data or [], user["email"])
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "category": row["category"],
            "lat": row["lat"],
            "lng": row["lng"],
            "status": row["status"],
            "severity": row["severity"],
            "verifications": row["verifications"],
            "created_at": row["created_at"],
            "image_url": row["image_url"],
            "resolution_image_url": row.get("resolution_image_url"),
            "resolution_note": row.get("resolution_note"),
            "resolved_at": row.get("resolved_at"),
            "verified_by_me": row["verified_by_me"],
            "is_mine": row["user_email"] == user["email"],
        }
        for row in rows
    ]


@router.get("/complaints/heatmap")
def heatmap_points(
    category: Optional[str] = Query(None),
    days: int = Query(HEATMAP_DEFAULT_DAYS, ge=1, le=HEATMAP_MAX_DAYS),
    user: dict = Depends(get_current_user),
):
    if category is not None and category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid category")

    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    sb = get_supabase()
    query = (
        sb.table("complaints")
        .select("lat, lng, severity, category")
        .gte("created_at", cutoff)
        .order("created_at", desc=True)
        .limit(HEATMAP_MAX_POINTS)
    )
    if category is not None:
        query = query.eq("category", category)

    rows = query.execute().data or []
    return [
        {
            "lat": row["lat"],
            "lng": row["lng"],
            "weight": HEATMAP_SEVERITY_WEIGHTS.get(row.get("severity"), 0.6),
            "category": row["category"],
        }
        for row in rows
    ]


@router.get("/complaints/nearby")
def nearby_complaints(
    lat: float = Query(...),
    lng: float = Query(...),
    category: str = Query(...),
    radius_m: float = Query(DEFAULT_RADIUS_M, gt=0, le=5000),
    user: dict = Depends(get_current_user),
):
    if category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid category")
    sb = get_supabase()
    res = (
        sb.table("complaints")
        .select("id, title, description, category, lat, lng, status, severity, created_at")
        .eq("category", category)
        .neq("status", "Resolved")
        .execute()
    )
    matches = find_nearby_open_complaints(res.data or [], lat, lng, category, radius_m=radius_m)
    return _attach_verifications(sb, matches, user["email"])


@router.get("/complaints/{complaint_id}")
def get_complaint(complaint_id: str, user: dict = Depends(get_current_user)):
    cid = _validate_uuid(complaint_id)
    sb = get_supabase()
    res = sb.table("complaints").select("*").eq("id", cid).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    return _attach_verifications(sb, res.data, user["email"])[0]


@router.patch("/complaints/{complaint_id}")
def update_complaint(
    complaint_id: str,
    body: ComplaintUpdate,
    user: dict = Depends(require_admin),
):
    cid = _validate_uuid(complaint_id)
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(
            status_code=422,
            detail="Provide status and/or severity to update",
        )

    sb = get_supabase()
    if updates.get("status") == "Resolved":
        existing_res = (
            sb.table("complaints")
            .select("resolution_image_url, resolved_at")
            .eq("id", cid)
            .limit(1)
            .execute()
        )
        if not existing_res.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
        if not existing_res.data[0].get("resolved_at"):
            updates["resolved_at"] = datetime.now(timezone.utc).isoformat()

    res = sb.table("complaints").update(updates).eq("id", cid).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    item = _attach_verifications(sb, res.data, user["email"])[0]
    if updates.get("status") == "Resolved" and not item.get("resolution_image_url"):
        item["warning"] = "No resolution photo was attached."
    return item


@router.post("/complaints/{complaint_id}/resolution")
async def upload_resolution(
    complaint_id: str,
    image: UploadFile = File(...),
    note: Optional[str] = Form(None),
    user: dict = Depends(require_admin),
):
    cid = _validate_uuid(complaint_id)
    clean_note = note.strip() if note is not None else None
    if clean_note is not None and len(clean_note) > MAX_RESOLUTION_NOTE_CHARS:
        raise HTTPException(
            status_code=422,
            detail=f"Resolution note must be {MAX_RESOLUTION_NOTE_CHARS} characters or fewer",
        )
    if clean_note == "":
        clean_note = None

    content, ext = await _validate_image_upload(image)
    if not content:
        raise HTTPException(status_code=422, detail="Uploaded image is empty")

    sb = get_supabase()
    existing = sb.table("complaints").select("id, user_email").eq("id", cid).limit(1).execute()
    if not existing.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    storage_path = f"{uuid.uuid4()}{ext}"
    sb.storage.from_(BUCKET_NAME).upload(
        storage_path,
        content,
        file_options={"content-type": image.content_type},
    )
    resolution_url = sb.storage.from_(BUCKET_NAME).get_public_url(storage_path)
    resolved_at = datetime.now(timezone.utc).isoformat()

    updated = (
        sb.table("complaints")
        .update(
            {
                "status": "Resolved",
                "resolution_image_url": resolution_url,
                "resolution_note": clean_note,
                "resolved_at": resolved_at,
            }
        )
        .eq("id", cid)
        .execute()
    )

    existing_notif = (
        sb.table("notifications")
        .select("id")
        .eq("complaint_id", cid)
        .eq("type", "resolved")
        .limit(1)
        .execute()
    )
    if not existing_notif.data:
        sb.table("notifications").insert(
            {
                "user_email": existing.data[0]["user_email"],
                "complaint_id": cid,
                "type": "resolved",
                "message": RESOLVED_NOTIFICATION_MESSAGE,
            }
        ).execute()

    return _attach_verifications(sb, updated.data, user["email"])[0]


@router.post("/complaints/{complaint_id}/verify")
def verify_complaint(complaint_id: str, user: dict = Depends(get_current_user)):
    cid = _validate_uuid(complaint_id)
    sb = get_supabase()

    exists = (
        sb.table("complaints")
        .select("id, category, status, severity, created_at, user_email")
        .eq("id", cid)
        .limit(1)
        .execute()
    )
    if not exists.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    row = exists.data[0]
    if row["user_email"] == user["email"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot verify your own complaint",
        )

    try:
        sb.table("verifications").insert(
            {"complaint_id": cid, "user_email": user["email"]}
        ).execute()
    except APIError as exc:
        if getattr(exc, "code", None) == "23505" or "duplicate" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already verified by this user",
            ) from exc
        raise

    count_res = (
        sb.table("verifications")
        .select("user_email", count="exact")
        .eq("complaint_id", cid)
        .execute()
    )
    total = count_res.count if count_res.count is not None else len(count_res.data or [])

    severity = row["severity"]
    if row["status"] != "Resolved":
        computed = compute_severity(row["category"], total, days_since(row.get("created_at")))
        if SEVERITY_RANK.get(computed, 0) > SEVERITY_RANK.get(severity, 0):
            sb.table("complaints").update({"severity": computed}).eq("id", cid).execute()
            severity = computed

    return {"id": cid, "verifications": total, "severity": severity}


@router.post("/complaints/{complaint_id}/resend")
def resend_complaint_email(complaint_id: str, user: dict = Depends(require_admin)):
    cid = _validate_uuid(complaint_id)
    sb = get_supabase()
    res = sb.table("complaints").select("*").eq("id", cid).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    row = res.data[0]
    prev_attempts = (row.get("email_status") or {}).get("attempts") or 0
    result = _dispatch_department_email(row, base_attempts=prev_attempts)
    return {"id": cid, "email_status": result}

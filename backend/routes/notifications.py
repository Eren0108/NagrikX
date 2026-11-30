import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from database import get_supabase
from routes.auth import get_current_user

router = APIRouter(tags=["notifications"])


def _validate_uuid(notification_id: str) -> str:
    try:
        return str(uuid.UUID(notification_id))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        ) from exc


@router.get("/notifications")
def list_notifications(user: dict = Depends(get_current_user)):
    sb = get_supabase()
    res = (
        sb.table("notifications")
        .select("*")
        .eq("user_email", user["email"])
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: str, user: dict = Depends(get_current_user)):
    nid = _validate_uuid(notification_id)
    sb = get_supabase()
    res = (
        sb.table("notifications")
        .update({"read": True})
        .eq("id", nid)
        .eq("user_email", user["email"])
        .execute()
    )
    if not res.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )
    return res.data[0]

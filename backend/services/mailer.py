import base64
import json
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx
import requests
from dotenv import load_dotenv

from services.departments import get_department, is_test_mode

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SMTP_TIMEOUT_SECONDS = 20
RESEND_API_URL = "https://api.resend.com/emails"
DEFAULT_RESEND_FROM = "onboarding@resend.dev"

CONTENT_TYPE_EXT = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def build_report_data(complaint: dict) -> dict:
    """Build the structured report.json payload for a complaint."""
    lat = complaint.get("lat")
    lng = complaint.get("lng")
    return {
        "id": complaint.get("id"),
        "title": complaint.get("title"),
        "category": complaint.get("category"),
        "severity": complaint.get("severity"),
        "description": complaint.get("description"),
        "lat": lat,
        "lng": lng,
        "google_maps_url": f"https://www.google.com/maps?q={lat},{lng}",
        "reporter": complaint.get("user_email"),
        "created_at": complaint.get("created_at"),
        "ai_prediction": complaint.get("ai_prediction"),
    }


def safe_error(exc: Exception, *secrets: str) -> str:
    """Format exception class and message while scrubbing secret values."""
    msg = str(exc) or exc.__class__.__name__
    for secret in secrets:
        if secret:
            msg = msg.replace(secret, "***")
    return f"{exc.__class__.__name__}: {msg}"


def get_mail_provider() -> str:
    """Return configured mail provider ('smtp' or 'resend')."""
    provider = os.getenv("MAIL_PROVIDER", "smtp").strip().lower() or "smtp"
    if provider not in {"smtp", "resend"}:
        raise ValueError(f"Unsupported MAIL_PROVIDER: {provider}")
    return provider


def get_smtp_config() -> tuple[str, int, str, str]:
    """Read and strip SMTP settings from environment."""
    host = os.getenv("SMTP_HOST", "").strip()
    port_raw = os.getenv("SMTP_PORT", "587").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    if not host or not user or not password or password == "your-app-password":
        raise ValueError("SMTP credentials are not configured in backend/.env")
    return host, int(port_raw), user, password


def get_resend_config() -> tuple[str, str]:
    """Read and strip Resend API credentials from environment."""
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    sender = os.getenv("RESEND_FROM", DEFAULT_RESEND_FROM).strip() or DEFAULT_RESEND_FROM
    if not api_key:
        raise ValueError("RESEND_API_KEY is not configured in environment")
    return api_key, sender


def deliver_email(msg: EmailMessage) -> None:
    """Send an EmailMessage using SMTP_SSL for port 465 or STARTTLS otherwise."""
    host, port, user, password = get_smtp_config()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(user, password)
            server.send_message(msg)


def _send_via_resend(
    to_email: str,
    subject: str,
    text_body: str,
    attachments: Optional[list[dict]] = None,
) -> None:
    """Send an email through Resend's HTTPS API using requests."""
    api_key, sender = get_resend_config()
    payload: dict = {
        "from": sender,
        "to": [to_email],
        "subject": subject,
        "text": text_body,
    }
    if attachments:
        payload["attachments"] = attachments

    resp = requests.post(
        RESEND_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=SMTP_TIMEOUT_SECONDS,
    )
    if resp.status_code >= 400:
        detail = ""
        try:
            err_body = resp.json()
            if isinstance(err_body, dict):
                detail = err_body.get("message") or err_body.get("name") or ""
        except Exception:
            detail = ""
        if not detail:
            detail = resp.text.strip()
        raise RuntimeError(f"Resend API error {resp.status_code}: {detail}".strip())


def _download_image(image_url: str) -> tuple[bytes, str, str]:
    resp = httpx.get(image_url, timeout=10.0)
    resp.raise_for_status()
    ctype = resp.headers.get("content-type", "").split(";")[0].strip().lower()
    ext = CONTENT_TYPE_EXT.get(ctype)
    if not ext:
        suffix = Path(urlparse(image_url).path).suffix.lstrip(".").lower()
        ext = suffix if suffix in {"jpg", "jpeg", "png", "webp"} else "jpg"
    subtype = "jpeg" if ext in {"jpg", "jpeg"} else ext
    return resp.content, subtype, ext


def send_complaint_email(complaint: dict, attempts: int = 1) -> dict:
    """Email complaint details, report.json, and optional photo. Never raises."""
    dept = get_department(complaint.get("category", ""))
    if dept is None:
        return {
            "state": "failed",
            "department": None,
            "to": None,
            "sent_at": None,
            "attempts": attempts,
            "error": "Unknown complaint category",
            "test_mode": True,
        }

    department = dept["department"]
    recipient = dept["to"]
    test_mode = dept["test_mode"]

    if not recipient:
        return {
            "state": "failed",
            "department": department,
            "to": None,
            "sent_at": None,
            "attempts": attempts,
            "error": "Recipient email is not configured",
            "test_mode": test_mode,
        }

    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    resend_api_key = os.getenv("RESEND_API_KEY", "").strip()

    try:
        provider = get_mail_provider()
        report = build_report_data(complaint)
        short_id = str(complaint.get("id", ""))[-6:]
        subject = (
            f"[NagrikX #{short_id}] {complaint.get('category')} - "
            f"{complaint.get('severity')} severity"
        )

        body_lines = [
            f"NagrikX Civic Complaint Report #{short_id}",
            f"Department: {department}",
            f"Test Mode: {'Yes (demo inbox)' if test_mode else 'No'}",
            "",
            f"Title: {report['title']}",
            f"Category: {report['category']}",
            f"Severity: {report['severity']}",
            f"Description: {report['description']}",
            f"Location: {report['lat']}, {report['lng']}",
            f"Google Maps: {report['google_maps_url']}",
            f"Reporter: {report['reporter']}",
            f"Created At: {report['created_at']}",
        ]
        text_body = "\n".join(body_lines)
        report_bytes = json.dumps(report, indent=2, default=str).encode("utf-8")

        image_payload: Optional[tuple[bytes, str, str]] = None
        image_url = complaint.get("image_url")
        if image_url:
            image_payload = _download_image(image_url)

        if provider == "resend":
            attachments = [
                {
                    "filename": "report.json",
                    "content": base64.b64encode(report_bytes).decode("ascii"),
                    "content_type": "application/json",
                }
            ]
            if image_payload is not None:
                img_bytes, subtype, ext = image_payload
                attachments.append(
                    {
                        "filename": f"complaint-{short_id}.{ext}",
                        "content": base64.b64encode(img_bytes).decode("ascii"),
                        "content_type": f"image/{subtype}",
                    }
                )
            _send_via_resend(recipient, subject, text_body, attachments=attachments)
        else:
            _, _, smtp_user, smtp_pass = get_smtp_config()
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = recipient
            msg.set_content(text_body)
            msg.add_attachment(
                report_bytes,
                maintype="application",
                subtype="json",
                filename="report.json",
            )
            if image_payload is not None:
                img_bytes, subtype, ext = image_payload
                msg.add_attachment(
                    img_bytes,
                    maintype="image",
                    subtype=subtype,
                    filename=f"complaint-{short_id}.{ext}",
                )
            deliver_email(msg)

        return {
            "state": "sent",
            "department": department,
            "to": recipient,
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "attempts": attempts,
            "error": None,
            "test_mode": test_mode,
        }
    except Exception as exc:
        return {
            "state": "failed",
            "department": department,
            "to": recipient,
            "sent_at": None,
            "attempts": attempts,
            "error": safe_error(exc, smtp_pass, resend_api_key),
            "test_mode": test_mode,
        }


def send_citizen_confirmation_email(complaint: dict, department: str, test_mode: bool) -> dict:
    """Send a short confirmation email to the citizen. Never raises."""
    citizen_email = str(complaint.get("user_email") or "").strip()
    if not citizen_email:
        return {"sent": False, "error": "Missing citizen email"}

    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    resend_api_key = os.getenv("RESEND_API_KEY", "").strip()
    try:
        provider = get_mail_provider()
        short_id = str(complaint.get("id", ""))[-6:]
        title = complaint.get("title", "")
        category = complaint.get("category", "")
        subject = f"[NagrikX #{short_id}] Report submitted to {department}"

        lines = [
            "Hello,",
            "",
            f"Your NagrikX complaint (#{short_id}) has been forwarded to {department}.",
            f"Title: {title}",
            f"Category: {category}",
            f"Department: {department}",
        ]
        if test_mode:
            lines.extend(
                [
                    "",
                    "Note: NagrikX is running in demo test mode, so this report was "
                    "delivered to the demo test inbox rather than the real department.",
                ]
            )

        if provider == "resend":
            recipient = citizen_email
            if is_test_mode():
                recipient = os.getenv("TEST_RECIPIENT", "").strip()
                if not recipient:
                    return {"sent": False, "error": "TEST_RECIPIENT is not configured"}
                lines.extend(
                    [
                        "",
                        f"Test Mode Routing: Sent to {recipient} instead of {citizen_email} "
                        "because EMAIL_TEST_MODE is true.",
                    ]
                )
            _send_via_resend(recipient, subject, "\n".join(lines))
        else:
            _, _, smtp_user, smtp_pass = get_smtp_config()
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = citizen_email
            msg.set_content("\n".join(lines))
            deliver_email(msg)

        return {"sent": True, "error": None}
    except Exception as exc:
        return {"sent": False, "error": safe_error(exc, smtp_pass, resend_api_key)}

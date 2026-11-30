import io
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route
from routes.complaints import BUCKET_NAME

client = TestClient(app)


def _make_png_bytes(color=(30, 180, 90)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), color=color).save(buf, format="PNG")
    return buf.getvalue()


PNG_ONE = _make_png_bytes((20, 120, 220))
PNG_TWO = _make_png_bytes((40, 200, 80))


def _unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@nagrikx.test"


@pytest.fixture()
def cleanup_state():
    state = {"emails": [], "complaint_ids": [], "storage_paths": []}
    yield state
    sb = get_supabase()
    for cid in state["complaint_ids"]:
        sb.table("complaints").delete().eq("id", cid).execute()
    for email in state["emails"]:
        sb.table("users").delete().eq("email", email).execute()
    if state["storage_paths"]:
        sb.storage.from_(BUCKET_NAME).remove(state["storage_paths"])


def _register_and_login(email: str, name: str, role: str = "citizen") -> str:
    client.post("/register", json={"name": name, "email": email, "password": "test-password"})
    if role == "admin":
        get_supabase().table("users").update({"role": "admin"}).eq("email", email).execute()
    return client.post("/login", json={"email": email, "password": "test-password"}).json()["token"]


def test_resolution_upload_permissions_validation_and_feeds(cleanup_state, monkeypatch):
    monkeypatch.setattr(
        complaints_route,
        "send_complaint_email",
        lambda complaint, attempts=1: {
            "state": "sent",
            "department": "Test Dept",
            "to": "demo@nagrikx.test",
            "sent_at": "2026-11-30T00:00:00Z",
            "attempts": attempts,
            "error": None,
            "test_mode": True,
        },
    )
    monkeypatch.setattr(
        complaints_route,
        "send_citizen_confirmation_email",
        lambda *args, **kwargs: {"sent": True, "error": None},
    )

    # Unauthenticated -> 401
    assert (
        client.post(
            "/complaints/00000000-0000-0000-0000-000000000000/resolution",
            files={"image": ("after.png", PNG_ONE, "image/png")},
        ).status_code
        == 401
    )

    cit_email = _unique_email("res_cit")
    adm_email = _unique_email("res_adm")
    cleanup_state["emails"].extend([cit_email, adm_email])

    hc = {"Authorization": f"Bearer {_register_and_login(cit_email, 'Res Cit')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm_email, 'Res Adm', role='admin')}"}

    created = client.post(
        "/complaints",
        headers=hc,
        data={
            "title": "Pothole to resolve",
            "description": "Before repair.",
            "category": "Road Damage",
            "lat": "23.9301",
            "lng": "86.5301",
        },
    )
    assert created.status_code == 201
    cid = created.json()["id"]
    cleanup_state["complaint_ids"].append(cid)

    # Citizen calling /resolution -> 403
    assert (
        client.post(
            f"/complaints/{cid}/resolution",
            headers=hc,
            files={"image": ("after.png", PNG_ONE, "image/png")},
        ).status_code
        == 403
    )

    # Disallowed .exe -> 422
    assert (
        client.post(
            f"/complaints/{cid}/resolution",
            headers=ha,
            files={"image": ("bad.exe", b"MZ\x90\x00", "application/x-msdownload")},
        ).status_code
        == 422
    )

    # Over 5 MB -> 422
    assert (
        client.post(
            f"/complaints/{cid}/resolution",
            headers=ha,
            files={"image": ("huge.png", b"0" * (5 * 1024 * 1024 + 1), "image/png")},
        ).status_code
        == 422
    )

    # Note > 500 chars -> 422
    assert (
        client.post(
            f"/complaints/{cid}/resolution",
            headers=ha,
            data={"note": "x" * 501},
            files={"image": ("after.png", PNG_ONE, "image/png")},
        ).status_code
        == 422
    )

    # First resolution upload succeeds
    res1 = client.post(
        f"/complaints/{cid}/resolution",
        headers=ha,
        data={"note": "Filled pothole and resurfaced."},
        files={"image": ("after1.png", PNG_ONE, "image/png")},
    )
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["status"] == "Resolved"
    assert body1["resolution_note"] == "Filled pothole and resurfaced."
    assert body1["resolved_at"] is not None
    url1 = body1["resolution_image_url"]
    assert url1 and BUCKET_NAME in url1
    cleanup_state["storage_paths"].append(url1.split(f"/{BUCKET_NAME}/")[-1].split("?")[0])

    notifs1 = client.get("/notifications", headers=hc).json()
    resolved_notifs1 = [n for n in notifs1 if n["type"] == "resolved" and n["complaint_id"] == cid]
    assert len(resolved_notifs1) == 1
    assert resolved_notifs1[0]["message"] == "Your complaint was marked resolved."

    # Repeat resolution upload replaces photo & note without adding a second notification
    res2 = client.post(
        f"/complaints/{cid}/resolution",
        headers=ha,
        data={"note": "Updated clear daylight photo."},
        files={"image": ("after2.png", PNG_TWO, "image/png")},
    )
    assert res2.status_code == 200
    body2 = res2.json()
    url2 = body2["resolution_image_url"]
    assert url2 and url2 != url1
    cleanup_state["storage_paths"].append(url2.split(f"/{BUCKET_NAME}/")[-1].split("?")[0])
    assert body2["resolution_note"] == "Updated clear daylight photo."

    notifs2 = client.get("/notifications", headers=hc).json()
    resolved_notifs2 = [n for n in notifs2 if n["type"] == "resolved" and n["complaint_id"] == cid]
    assert len(resolved_notifs2) == 1

    # GET /complaints and GET /complaints/{id} include resolution fields
    detail = client.get(f"/complaints/{cid}", headers=hc).json()
    assert detail["resolution_image_url"] == url2
    assert detail["resolution_note"] == "Updated clear daylight photo."
    assert detail["resolved_at"] is not None

    cit_list = client.get("/complaints", headers=hc).json()
    assert cit_list[0]["resolution_image_url"] == url2

    # Resolved complaint is excluded from community feed, still included in heatmap
    comm = client.get(
        "/complaints/community",
        headers=hc,
        params={"min_lat": 23.929, "max_lat": 23.931, "min_lng": 86.529, "max_lng": 86.531},
    ).json()
    assert all(item["id"] != cid for item in comm)

    hm = client.get("/complaints/heatmap", headers=hc, params={"days": 7}).json()
    assert any(round(p["lat"], 4) == 23.9301 for p in hm)

    # PATCH status Resolved without photo is allowed and includes a warning
    r_no_photo = client.post(
        "/complaints",
        headers=hc,
        data={
            "title": "No photo resolve",
            "description": "Resolved via PATCH.",
            "category": "Garbage",
            "lat": "23.9305",
            "lng": "86.5305",
        },
    )
    cid2 = r_no_photo.json()["id"]
    cleanup_state["complaint_ids"].append(cid2)

    patched = client.patch(f"/complaints/{cid2}", headers=ha, json={"status": "Resolved"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "Resolved"
    assert "no resolution photo" in patched.json().get("warning", "").lower()

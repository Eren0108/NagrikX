import json
import os
import sys
import uuid
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes.complaints import BUCKET_NAME

client = TestClient(app)

# Minimal valid 1x1 PNG bytes
TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00\x00"
    b"\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
)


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
    res = client.post("/login", json={"email": email, "password": "test-password"})
    return res.json()["token"]


def test_complaints_require_auth():
    assert client.get("/complaints").status_code == 401
    assert client.get("/dashboard/stats").status_code == 401
    assert (
        client.post(
            "/complaints",
            data={
                "title": "No auth",
                "description": "Missing bearer token",
                "category": "Garbage",
                "lat": "23.7957",
                "lng": "86.4304",
            },
        ).status_code
        == 401
    )
    assert client.patch("/complaints/00000000-0000-0000-0000-000000000000", json={"status": "Resolved"}).status_code == 401
    assert client.post("/complaints/00000000-0000-0000-0000-000000000000/verify").status_code == 401


def test_complaint_crud_image_upload_stats_and_verify(cleanup_state):
    c1_email = _unique_email("cit1")
    c2_email = _unique_email("cit2")
    admin_email = _unique_email("adm")
    cleanup_state["emails"].extend([c1_email, c2_email, admin_email])

    c1_token = _register_and_login(c1_email, "Citizen One")
    c2_token = _register_and_login(c2_email, "Citizen Two")
    admin_token = _register_and_login(admin_email, "Admin User", role="admin")

    h1 = {"Authorization": f"Bearer {c1_token}"}
    h2 = {"Authorization": f"Bearer {c2_token}"}
    ha = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create complaint without image
    no_img = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Pothole near Bank More",
            "description": "Deep crater on the main lane.",
            "category": "Road Damage",
            "lat": "23.7885",
            "lng": "86.4188",
        },
    )
    assert no_img.status_code == 201
    no_img_body = no_img.json()
    assert no_img_body["email_status"] == {"state": "sending"}
    cid1 = no_img_body["id"]
    cleanup_state["complaint_ids"].append(cid1)

    detail1 = client.get(f"/complaints/{cid1}", headers=h1)
    assert detail1.status_code == 200
    d1 = detail1.json()
    assert d1["image_url"] is None
    assert d1["status"] == "Pending"
    assert d1["severity"] == "Medium"
    assert d1["verifications"] == 0
    assert d1["email_status"]["state"] in {"sent", "failed"}
    assert "attempts" in d1["email_status"]

    # 2. Reject invalid image type
    bad_img = client.post(
        "/complaints",
        headers=h2,
        data={
            "title": "Bad file",
            "description": "Uploading text instead of image.",
            "category": "Garbage",
            "lat": "23.8012",
            "lng": "86.4362",
        },
        files={"image": ("note.txt", b"hello", "text/plain")},
    )
    assert bad_img.status_code == 422

    # 3. Create complaint with valid PNG image uploaded to Supabase Storage
    with_img = client.post(
        "/complaints",
        headers=h2,
        data={
            "title": "Broken streetlight near ISM",
            "description": "Lamp pole completely dark.",
            "category": "Streetlight",
            "lat": "23.8143",
            "lng": "86.4412",
        },
        files={"image": ("street.png", TINY_PNG, "image/png")},
    )
    assert with_img.status_code == 201
    cid2 = with_img.json()["id"]
    cleanup_state["complaint_ids"].append(cid2)

    detail2 = client.get(f"/complaints/{cid2}", headers=h2).json()
    assert detail2["image_url"] and BUCKET_NAME in detail2["image_url"]
    storage_obj = detail2["image_url"].split(f"/{BUCKET_NAME}/")[-1].split("?")[0]
    cleanup_state["storage_paths"].append(storage_obj)

    # 4. Citizen list scopes to own complaints; admin list includes both
    c1_list = client.get("/complaints", headers=h1).json()
    assert [c["id"] for c in c1_list] == [cid1]

    admin_list = client.get("/complaints", headers=ha).json()
    admin_ids = {c["id"] for c in admin_list}
    assert cid1 in admin_ids and cid2 in admin_ids

    # 5. Citizen stats scope to own complaints
    c1_stats = client.get("/dashboard/stats", headers=h1).json()
    assert c1_stats == {"total": 1, "pending": 1, "in_progress": 0, "resolved": 0}

    admin_stats = client.get("/dashboard/stats", headers=ha).json()
    assert admin_stats["total"] >= 2

    # 6. Citizen PATCH -> 403; Admin PATCH updates status & severity; extra field -> 422
    assert (
        client.patch(f"/complaints/{cid1}", headers=h1, json={"status": "Resolved"}).status_code
        == 403
    )
    assert client.post(f"/complaints/{cid1}/resend", headers=h1).status_code == 403
    resend_res = client.post(f"/complaints/{cid1}/resend", headers=ha)
    assert resend_res.status_code == 200
    assert resend_res.json()["email_status"]["attempts"] >= 2
    assert (
        client.patch(
            f"/complaints/{cid1}", headers=ha, json={"status": "Resolved", "title": "Hack"}
        ).status_code
        == 422
    )
    patched = client.patch(
        f"/complaints/{cid1}",
        headers=ha,
        json={"status": "In Progress", "severity": "High"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "In Progress"
    assert patched.json()["severity"] == "High"

    # 7. Reporter cannot verify own complaint; verify once per user; repeat returns 400;
    # verified_by_me reflects caller; other verifiers' emails are never exposed
    assert client.post(f"/complaints/{cid1}/verify", headers=h1).status_code == 400

    before_detail = client.get(f"/complaints/{cid1}", headers=h2)
    assert before_detail.status_code == 200
    assert before_detail.json()["verified_by_me"] is False

    v1 = client.post(f"/complaints/{cid1}/verify", headers=h2)
    assert v1.status_code == 200
    assert v1.json()["verifications"] == 1

    after_detail_c2 = client.get(f"/complaints/{cid1}", headers=h2)
    assert after_detail_c2.json()["verified_by_me"] is True
    assert c2_email not in after_detail_c2.text

    admin_list_after_v1 = client.get("/complaints", headers=ha)
    admin_row = next(r for r in admin_list_after_v1.json() if r["id"] == cid1)
    assert admin_row["verified_by_me"] is False
    assert c2_email not in json.dumps(admin_row)

    v1_dup = client.post(f"/complaints/{cid1}/verify", headers=h2)
    assert v1_dup.status_code == 400

    v2 = client.post(f"/complaints/{cid1}/verify", headers=ha)
    assert v2.status_code == 200
    assert v2.json()["verifications"] == 2
    assert c2_email not in v2.text

    after_detail_c2_again = client.get(f"/complaints/{cid1}", headers=h2)
    assert admin_email not in after_detail_c2_again.text
    after_list_adm = client.get("/complaints", headers=ha)
    assert next(r for r in after_list_adm.json() if r["id"] == cid1)["verified_by_me"] is True

    # 8. Missing complaint -> 404
    assert client.get("/complaints/not-a-uuid", headers=h1).status_code == 404
    assert (
        client.get("/complaints/00000000-0000-0000-0000-000000000000", headers=h1).status_code
        == 404
    )


def test_upload_validation_public_url_and_no_service_key_leak(cleanup_state):
    service_key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
    assert bool(service_key)

    email = _unique_email("sec")
    cleanup_state["emails"].append(email)

    reg_res = client.post(
        "/register",
        json={"name": "Sec Tester", "email": email, "password": "test-password"},
    )
    login_res = client.post("/login", json={"email": email, "password": "test-password"})
    headers = {"Authorization": f"Bearer {login_res.json()['token']}"}

    # .exe upload rejected with 422
    exe_res = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Exe upload test",
            "description": "Should reject executable files.",
            "category": "Garbage",
            "lat": "23.7957",
            "lng": "86.4304",
        },
        files={"image": ("payload.exe", b"MZ\x90\x00", "application/x-msdownload")},
    )
    assert exe_res.status_code == 422

    # > 5 MB upload rejected with 422
    oversize_bytes = b"0" * (5 * 1024 * 1024 + 1)
    big_res = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Oversize upload test",
            "description": "Should reject files over 5 MB.",
            "category": "Road Damage",
            "lat": "23.7957",
            "lng": "86.4304",
        },
        files={"image": ("oversize.png", oversize_bytes, "image/png")},
    )
    assert big_res.status_code == 422

    # Valid image returns public URL that loads HTTP 200
    ok_res = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Public URL check",
            "description": "Verify public storage URL returns 200.",
            "category": "Water Leakage",
            "lat": "23.7957",
            "lng": "86.4304",
        },
        files={"image": ("leak.png", TINY_PNG, "image/png")},
    )
    assert ok_res.status_code == 201
    cid = ok_res.json()["id"]
    cleanup_state["complaint_ids"].append(cid)

    detail_res = client.get(f"/complaints/{cid}", headers=headers)
    assert detail_res.status_code == 200
    image_url = detail_res.json()["image_url"]
    assert image_url
    storage_obj = image_url.split(f"/{BUCKET_NAME}/")[-1].split("?")[0]
    cleanup_state["storage_paths"].append(storage_obj)

    public_fetch = httpx.get(image_url, timeout=10)
    assert public_fetch.status_code == 200

    list_res = client.get("/complaints", headers=headers)
    stats_res = client.get("/dashboard/stats", headers=headers)

    for resp in (reg_res, login_res, exe_res, big_res, ok_res, detail_res, list_res, stats_res):
        assert service_key not in resp.text, "SUPABASE_SERVICE_KEY leaked in response"

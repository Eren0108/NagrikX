import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route

client = TestClient(app)

EXPECTED_COMMUNITY_KEYS = {
    "id",
    "title",
    "category",
    "lat",
    "lng",
    "status",
    "severity",
    "verifications",
    "created_at",
    "image_url",
    "resolution_image_url",
    "resolution_note",
    "resolved_at",
    "verified_by_me",
    "is_mine",
}


def _unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@nagrikx.test"


@pytest.fixture()
def cleanup_state():
    state = {"emails": [], "complaint_ids": []}
    yield state
    sb = get_supabase()
    for cid in state["complaint_ids"]:
        sb.table("complaints").delete().eq("id", cid).execute()
    for email in state["emails"]:
        sb.table("users").delete().eq("email", email).execute()


def _register_and_login(email: str, name: str, role: str = "citizen") -> str:
    client.post("/register", json={"name": name, "email": email, "password": "test-password"})
    if role == "admin":
        get_supabase().table("users").update({"role": "admin"}).eq("email", email).execute()
    return client.post("/login", json={"email": email, "password": "test-password"}).json()["token"]


def test_community_feed_public_fields_filters_and_auth(cleanup_state, monkeypatch):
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

    assert client.get("/complaints/community").status_code == 401

    u1 = _unique_email("comm1")
    u2 = _unique_email("comm2")
    adm = _unique_email("comm_adm")
    cleanup_state["emails"].extend([u1, u2, adm])

    h1 = {"Authorization": f"Bearer {_register_and_login(u1, 'Comm One')}"}
    h2 = {"Authorization": f"Bearer {_register_and_login(u2, 'Comm Two')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm, 'Comm Adm', role='admin')}"}

    # Isolated bounding box coordinates
    r_other = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Other user open pothole",
            "description": "Private description should stay hidden.",
            "category": "Road Damage",
            "lat": "23.9100",
            "lng": "86.5100",
        },
    )
    cid_other = r_other.json()["id"]
    cleanup_state["complaint_ids"].append(cid_other)

    r_mine = client.post(
        "/complaints",
        headers=h2,
        data={
            "title": "Caller open garbage",
            "description": "My own complaint.",
            "category": "Garbage",
            "lat": "23.9110",
            "lng": "86.5110",
        },
    )
    cid_mine = r_mine.json()["id"]
    cleanup_state["complaint_ids"].append(cid_mine)

    r_resolved = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Resolved drain",
            "description": "Should not appear in community.",
            "category": "Drainage",
            "lat": "23.9120",
            "lng": "86.5120",
        },
    )
    cid_resolved = r_resolved.json()["id"]
    cleanup_state["complaint_ids"].append(cid_resolved)
    client.patch(f"/complaints/{cid_resolved}", headers=ha, json={"status": "Resolved"})

    # Caller u2 fetches community feed within bounding box
    feed_res = client.get(
        "/complaints/community",
        headers=h2,
        params={
            "min_lat": 23.909,
            "max_lat": 23.915,
            "min_lng": 86.509,
            "max_lng": 86.515,
        },
    )
    assert feed_res.status_code == 200
    feed = feed_res.json()

    ids = [item["id"] for item in feed]
    assert cid_other in ids
    assert cid_mine in ids
    assert cid_resolved not in ids

    # Never leak user_email, email_status, ai_prediction, or other user's email
    assert u1 not in feed_res.text
    assert u2 not in feed_res.text
    assert "email_status" not in feed_res.text
    assert "ai_prediction" not in feed_res.text

    for item in feed:
        assert set(item.keys()) == EXPECTED_COMMUNITY_KEYS

    other_item = next(item for item in feed if item["id"] == cid_other)
    mine_item = next(item for item in feed if item["id"] == cid_mine)
    assert other_item["is_mine"] is False
    assert other_item["verified_by_me"] is False
    assert mine_item["is_mine"] is True

    # Category filter
    cat_res = client.get(
        "/complaints/community",
        headers=h2,
        params={
            "category": "Road Damage",
            "min_lat": 23.909,
            "max_lat": 23.915,
            "min_lng": 86.509,
            "max_lng": 86.515,
        },
    )
    assert [item["id"] for item in cat_res.json()] == [cid_other]

    # Verify updates verified_by_me in community feed
    client.post(f"/complaints/{cid_other}/verify", headers=h2)
    after_verify = client.get(
        "/complaints/community",
        headers=h2,
        params={"min_lat": 23.909, "max_lat": 23.915, "min_lng": 86.509, "max_lng": 86.515},
    ).json()
    other_after = next(item for item in after_verify if item["id"] == cid_other)
    assert other_after["verifications"] == 1
    assert other_after["verified_by_me"] is True

    # GET /complaints still returns owner's full complaint shape unchanged
    own_list = client.get("/complaints", headers=h2).json()
    assert own_list[0]["user_email"] == u2
    assert "email_status" in own_list[0]

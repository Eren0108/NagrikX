import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route

client = TestClient(app)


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


def test_heatmap_weights_filters_window_and_privacy(cleanup_state, monkeypatch):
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

    assert client.get("/complaints/heatmap").status_code == 401

    u1 = _unique_email("hm1")
    u2 = _unique_email("hm2")
    adm = _unique_email("hm_adm")
    cleanup_state["emails"].extend([u1, u2, adm])

    h1 = {"Authorization": f"Bearer {_register_and_login(u1, 'HM One')}"}
    h2 = {"Authorization": f"Bearer {_register_and_login(u2, 'HM Two')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm, 'HM Adm', role='admin')}"}

    assert client.get("/complaints/heatmap", headers=h2, params={"days": 366}).status_code == 422
    assert client.get("/complaints/heatmap", headers=h2, params={"days": 0}).status_code == 422

    # Distinct coordinates so we can isolate our test points cleanly
    # 1. Resolved Low complaint by u1
    r_res = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Secret resolved title",
            "description": "Secret description",
            "category": "Garbage",
            "lat": "23.9201",
            "lng": "86.5201",
        },
    )
    cid_res = r_res.json()["id"]
    cleanup_state["complaint_ids"].append(cid_res)
    client.patch(
        f"/complaints/{cid_res}",
        headers=ha,
        json={"status": "Resolved", "severity": "Low"},
    )

    # 2. High severity Road Damage by u1
    r_high = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Secret high title",
            "description": "Secret description 2",
            "category": "Road Damage",
            "lat": "23.9202",
            "lng": "86.5202",
        },
    )
    cid_high = r_high.json()["id"]
    cleanup_state["complaint_ids"].append(cid_high)
    client.patch(f"/complaints/{cid_high}", headers=ha, json={"severity": "High"})

    # 3. Old complaint (120 days old) by u1
    r_old = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Old pothole",
            "description": "Older than 90 days",
            "category": "Road Damage",
            "lat": "23.9203",
            "lng": "86.5203",
        },
    )
    cid_old = r_old.json()["id"]
    cleanup_state["complaint_ids"].append(cid_old)
    old_ts = (datetime.now(timezone.utc) - timedelta(days=120)).isoformat()
    get_supabase().table("complaints").update({"created_at": old_ts}).eq("id", cid_old).execute()

    # Caller u2 fetches default 90-day heatmap -> includes resolved + high, excludes 120d old
    hm_90 = client.get("/complaints/heatmap", headers=h2)
    assert hm_90.status_code == 200
    pts_90 = hm_90.json()
    assert len(pts_90) <= 2000

    for p in pts_90:
        assert set(p.keys()) == {"lat", "lng", "weight", "category"}
    assert "Secret" not in hm_90.text
    assert u1 not in hm_90.text

    test_pts_90 = [p for p in pts_90 if abs(p["lat"] - 23.920) < 0.005]
    assert len(test_pts_90) == 2
    by_lat = {round(p["lat"], 4): p for p in test_pts_90}
    assert by_lat[23.9201]["weight"] == 0.3
    assert by_lat[23.9202]["weight"] == 1.0
    assert 23.9203 not in by_lat

    # days=180 includes the 120-day-old complaint
    hm_180 = client.get("/complaints/heatmap", headers=h2, params={"days": 180}).json()
    test_lats_180 = {round(p["lat"], 4) for p in hm_180 if abs(p["lat"] - 23.920) < 0.005}
    assert test_lats_180 == {23.9201, 23.9202, 23.9203}

    # category filter works
    hm_garb = client.get(
        "/complaints/heatmap",
        headers=h2,
        params={"category": "Garbage", "days": 180},
    ).json()
    assert all(p["category"] == "Garbage" for p in hm_garb)
    assert any(round(p["lat"], 4) == 23.9201 for p in hm_garb)

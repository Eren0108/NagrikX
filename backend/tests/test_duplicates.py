import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route
from services.duplicates import find_nearby_open_complaints, haversine_meters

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


def test_haversine_and_find_nearby_open_complaints():
    base_lat, base_lng = 23.7957, 86.4304
    # ~11m north
    close_lat = 23.7958
    # ~111m north
    far_lat = 23.7967

    assert haversine_meters(base_lat, base_lng, close_lat, base_lng) < 20
    assert haversine_meters(base_lat, base_lng, far_lat, base_lng) > 100

    rows = [
        {"id": "1", "category": "Road Damage", "status": "Pending", "lat": close_lat, "lng": base_lng},
        {"id": "2", "category": "Road Damage", "status": "Resolved", "lat": base_lat, "lng": base_lng},
        {"id": "3", "category": "Garbage", "status": "Pending", "lat": base_lat, "lng": base_lng},
        {"id": "4", "category": "Road Damage", "status": "In Progress", "lat": far_lat, "lng": base_lng},
    ]

    matches = find_nearby_open_complaints(rows, base_lat, base_lng, "Road Damage")
    assert [m["id"] for m in matches] == ["1"]
    assert matches[0]["distance_m"] < 20


def test_nearby_endpoint_matches_close_open_same_category_only(cleanup_state, monkeypatch):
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

    assert (
        client.get(
            "/complaints/nearby",
            params={"lat": 23.7957, "lng": 86.4304, "category": "Road Damage"},
        ).status_code
        == 401
    )

    c1 = _unique_email("dup1")
    c2 = _unique_email("dup2")
    adm = _unique_email("dup_adm")
    cleanup_state["emails"].extend([c1, c2, adm])

    h1 = {"Authorization": f"Bearer {_register_and_login(c1, 'Dup One')}"}
    h2 = {"Authorization": f"Bearer {_register_and_login(c2, 'Dup Two')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm, 'Dup Adm', role='admin')}"}

    # Use isolated test coordinates so unrelated records never interfere
    lat0, lng0 = 23.9510, 86.5510

    r_open = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Open pothole",
            "description": "Pothole at junction.",
            "category": "Road Damage",
            "lat": str(lat0),
            "lng": str(lng0),
        },
    )
    cid_open = r_open.json()["id"]
    cleanup_state["complaint_ids"].append(cid_open)

    # Resolved complaint at exact same spot -> must be ignored
    r_res = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Resolved pothole",
            "description": "Fixed pothole.",
            "category": "Road Damage",
            "lat": str(lat0),
            "lng": str(lng0),
        },
    )
    cid_res = r_res.json()["id"]
    cleanup_state["complaint_ids"].append(cid_res)
    client.patch(f"/complaints/{cid_res}", headers=ha, json={"status": "Resolved"})

    # Different category at exact same spot -> must be ignored
    r_garb = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Garbage nearby",
            "description": "Garbage pile.",
            "category": "Garbage",
            "lat": str(lat0),
            "lng": str(lng0),
        },
    )
    cid_garb = r_garb.json()["id"]
    cleanup_state["complaint_ids"].append(cid_garb)

    # Second reporter checks ~11m away for Road Damage -> finds only cid_open
    nearby = client.get(
        "/complaints/nearby",
        headers=h2,
        params={"lat": lat0 + 0.0001, "lng": lng0, "category": "Road Damage"},
    )
    assert nearby.status_code == 200
    items = nearby.json()
    assert [i["id"] for i in items] == [cid_open]
    assert items[0]["distance_m"] <= 50.0

    # Far location (~150m away) -> empty
    far = client.get(
        "/complaints/nearby",
        headers=h2,
        params={"lat": lat0 + 0.0014, "lng": lng0, "category": "Road Damage"},
    )
    assert far.status_code == 200
    assert far.json() == []

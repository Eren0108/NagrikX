import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route
from services.severity import SEVERITY_RANK, compute_severity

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


def test_compute_severity_low_medium_high_and_monotonic():
    assert compute_severity("Garbage", 0, 0) == "Low"
    assert compute_severity("Streetlight", 0, 0) == "Low"
    assert compute_severity("Road Damage", 0, 0) == "Medium"
    assert compute_severity("Water Leakage", 0, 0) == "Medium"
    assert compute_severity("Water Leakage", 2, 0) == "High"
    assert compute_severity("Garbage", 0, 4) == "High"

    for category in ("Road Damage", "Garbage", "Water Leakage", "Drainage", "Streetlight"):
        prev_v = -1
        for v in range(0, 8):
            rank = SEVERITY_RANK[compute_severity(category, v, 0)]
            assert rank >= prev_v
            prev_v = rank

        prev_d = -1
        for d in range(0, 8):
            rank = SEVERITY_RANK[compute_severity(category, 0, d)]
            assert rank >= prev_d
            prev_d = rank


def test_api_uses_computed_severity_on_create_and_never_lowers_on_verify(
    cleanup_state, monkeypatch
):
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

    c1_email = _unique_email("sev_c1")
    c2_email = _unique_email("sev_c2")
    adm_email = _unique_email("sev_adm")
    cleanup_state["emails"].extend([c1_email, c2_email, adm_email])

    h1 = {"Authorization": f"Bearer {_register_and_login(c1_email, 'Sev Cit1')}"}
    h2 = {"Authorization": f"Bearer {_register_and_login(c2_email, 'Sev Cit2')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm_email, 'Sev Adm', role='admin')}"}

    # Garbage starts at Low (matches compute_severity("Garbage", 0, 0))
    r_garbage = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Garbage pile",
            "description": "Uncollected bags in lane.",
            "category": "Garbage",
            "lat": "23.8054",
            "lng": "86.4281",
        },
    )
    assert r_garbage.status_code == 201
    cid_garbage = r_garbage.json()["id"]
    cleanup_state["complaint_ids"].append(cid_garbage)

    d_garbage = client.get(f"/complaints/{cid_garbage}", headers=h1).json()
    assert d_garbage["severity"] == compute_severity("Garbage", 0, 0) == "Low"

    # Admin sets Garbage complaint to High; verify must NEVER lower it
    client.patch(f"/complaints/{cid_garbage}", headers=ha, json={"severity": "High"})
    v_high = client.post(f"/complaints/{cid_garbage}/verify", headers=h2)
    assert v_high.status_code == 200
    assert v_high.json()["severity"] == "High"
    assert client.get(f"/complaints/{cid_garbage}", headers=h1).json()["severity"] == "High"

    # Water Leakage starts at Medium, escalates to High after 2 verifications
    r_water = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Water pipe leak",
            "description": "Main pipe leaking steadily.",
            "category": "Water Leakage",
            "lat": "23.8168",
            "lng": "86.4519",
        },
    )
    assert r_water.status_code == 201
    cid_water = r_water.json()["id"]
    cleanup_state["complaint_ids"].append(cid_water)
    assert client.get(f"/complaints/{cid_water}", headers=h1).json()["severity"] == "Medium"

    assert client.post(f"/complaints/{cid_water}/verify", headers=h2).json()["severity"] == "Medium"
    assert client.post(f"/complaints/{cid_water}/verify", headers=ha).json()["severity"] == "High"

    # Resolved complaint severity is not changed on verify
    r_resolved = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Resolved streetlight",
            "description": "Already fixed lamp.",
            "category": "Streetlight",
            "lat": "23.8143",
            "lng": "86.4412",
        },
    )
    cid_resolved = r_resolved.json()["id"]
    cleanup_state["complaint_ids"].append(cid_resolved)
    client.patch(
        f"/complaints/{cid_resolved}",
        headers=ha,
        json={"status": "Resolved", "severity": "Low"},
    )
    v_res = client.post(f"/complaints/{cid_resolved}/verify", headers=h2)
    assert v_res.status_code == 200
    assert v_res.json()["severity"] == "Low"

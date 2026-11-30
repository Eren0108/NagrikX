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


def test_notification_created_only_on_success_and_isolated_per_user(cleanup_state, monkeypatch):
    c1_email = _unique_email("notif1")
    c2_email = _unique_email("notif2")
    cleanup_state["emails"].extend([c1_email, c2_email])

    h1 = {"Authorization": f"Bearer {_register_and_login(c1_email, 'Cit One')}"}
    h2 = {"Authorization": f"Bearer {_register_and_login(c2_email, 'Cit Two')}"}

    # 1. Mock successful send in test_mode=True -> creates 1 email_sent notification with demo inbox wording
    def fake_send_ok_test(complaint, attempts=1):
        return {
            "state": "sent",
            "department": "Public Works Dept (Roads)",
            "to": "demo@nagrikx.test",
            "sent_at": "2026-11-30T00:00:00Z",
            "attempts": attempts,
            "error": None,
            "test_mode": True,
        }

    monkeypatch.setattr(complaints_route, "send_complaint_email", fake_send_ok_test)
    monkeypatch.setattr(
        complaints_route,
        "send_citizen_confirmation_email",
        lambda *args, **kwargs: {"sent": False, "error": "confirmation failed"},
    )

    res1 = client.post(
        "/complaints",
        headers=h1,
        data={
            "title": "Test mode notif",
            "description": "Road damage near Bank More.",
            "category": "Road Damage",
            "lat": "23.7957",
            "lng": "86.4304",
        },
    )
    assert res1.status_code == 201
    cid1 = res1.json()["id"]
    cleanup_state["complaint_ids"].append(cid1)

    notifs1 = client.get("/notifications", headers=h1).json()
    assert len(notifs1) == 1
    n1 = notifs1[0]
    assert n1["type"] == "email_sent"
    assert n1["read"] is False
    assert "demo test inbox" in n1["message"].lower()
    assert "not to the real department" in n1["message"].lower()

    # Citizen 2 sees 0 notifications and gets 404 trying to mark Citizen 1's notification read
    assert client.get("/notifications", headers=h2).json() == []
    assert client.post(f"/notifications/{n1['id']}/read", headers=h2).status_code == 404

    # Citizen 1 can mark own notification read
    read_res = client.post(f"/notifications/{n1['id']}/read", headers=h1)
    assert read_res.status_code == 200
    assert read_res.json()["read"] is True

    # 2. Live mode wording (test_mode=False)
    def fake_send_ok_live(complaint, attempts=1):
        return {
            "state": "sent",
            "department": "Water Supply Board",
            "to": "water@example.gov.in",
            "sent_at": "2026-11-30T00:00:00Z",
            "attempts": attempts,
            "error": None,
            "test_mode": False,
        }

    monkeypatch.setattr(complaints_route, "send_complaint_email", fake_send_ok_live)
    res2 = client.post(
        "/complaints",
        headers=h2,
        data={
            "title": "Live mode notif",
            "description": "Water leak at Steel Gate.",
            "category": "Water Leakage",
            "lat": "23.8168",
            "lng": "86.4519",
        },
    )
    cid2 = res2.json()["id"]
    cleanup_state["complaint_ids"].append(cid2)

    notifs2 = client.get("/notifications", headers=h2).json()
    assert len(notifs2) == 1
    assert notifs2[0]["message"] == "Your complaint was emailed to Water Supply Board."

    # 3. Failed send must NOT create an email_sent notification
    def fake_send_fail(complaint, attempts=1):
        return {
            "state": "failed",
            "department": "Street Lighting Dept",
            "to": "demo@nagrikx.test",
            "sent_at": None,
            "attempts": attempts,
            "error": "SMTP failure",
            "test_mode": True,
        }

    monkeypatch.setattr(complaints_route, "send_complaint_email", fake_send_fail)
    res3 = client.post(
        "/complaints",
        headers=h2,
        data={
            "title": "Failed send notif",
            "description": "Streetlight out near ISM.",
            "category": "Streetlight",
            "lat": "23.8143",
            "lng": "86.4412",
        },
    )
    cid3 = res3.json()["id"]
    cleanup_state["complaint_ids"].append(cid3)

    notifs2_after = client.get("/notifications", headers=h2).json()
    assert all(n["type"] != "email_sent" or n["complaint_id"] != cid3 for n in notifs2_after)


def test_retries_three_times_creates_failed_notification_and_resend_dedupes(
    cleanup_state, monkeypatch
):
    cit_email = _unique_email("retry_cit")
    adm_email = _unique_email("retry_adm")
    cleanup_state["emails"].extend([cit_email, adm_email])

    hc = {"Authorization": f"Bearer {_register_and_login(cit_email, 'Retry Cit')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(adm_email, 'Retry Adm', role='admin')}"}

    sleeps = []
    monkeypatch.setattr(complaints_route.time, "sleep", lambda s: sleeps.append(s))

    attempts_seen = []

    def always_fail(complaint, attempts=1):
        attempts_seen.append(attempts)
        return {
            "state": "failed",
            "department": "Stormwater & Drainage Dept",
            "to": "demo@nagrikx.test",
            "sent_at": None,
            "attempts": attempts,
            "error": "Simulated SMTP failure",
            "test_mode": True,
        }

    monkeypatch.setattr(complaints_route, "send_complaint_email", always_fail)

    res = client.post(
        "/complaints",
        headers=hc,
        data={
            "title": "Blocked drain retry test",
            "description": "Testing 3 retry attempts.",
            "category": "Drainage",
            "lat": "23.7991",
            "lng": "86.4309",
        },
    )
    assert res.status_code == 201
    cid = res.json()["id"]
    cleanup_state["complaint_ids"].append(cid)

    assert attempts_seen == [1, 2, 3]
    assert sleeps == [2, 5]

    detail = client.get(f"/complaints/{cid}", headers=hc).json()
    assert detail["email_status"]["state"] == "failed"
    assert detail["email_status"]["attempts"] == 3

    notifs = client.get("/notifications", headers=hc).json()
    assert len(notifs) == 1
    assert notifs[0]["type"] == "email_failed"
    assert (
        notifs[0]["message"]
        == "We could not email the department yet. An administrator can resend it."
    )

    # Admin resends after SMTP recovers -> creates one email_sent notification; repeat resend does not duplicate
    def now_succeed(complaint, attempts=1):
        return {
            "state": "sent",
            "department": "Stormwater & Drainage Dept",
            "to": "demo@nagrikx.test",
            "sent_at": "2026-11-30T00:05:00Z",
            "attempts": attempts,
            "error": None,
            "test_mode": True,
        }

    monkeypatch.setattr(complaints_route, "send_complaint_email", now_succeed)
    monkeypatch.setattr(
        complaints_route,
        "send_citizen_confirmation_email",
        lambda *args, **kwargs: {"sent": True, "error": None},
    )

    r1 = client.post(f"/complaints/{cid}/resend", headers=ha)
    assert r1.status_code == 200
    assert r1.json()["email_status"]["state"] == "sent"
    assert r1.json()["email_status"]["attempts"] == 4

    r2 = client.post(f"/complaints/{cid}/resend", headers=ha)
    assert r2.status_code == 200

    notifs_after = client.get("/notifications", headers=hc).json()
    sent_notifs = [n for n in notifs_after if n["type"] == "email_sent" and n["complaint_id"] == cid]
    assert len(sent_notifs) == 1

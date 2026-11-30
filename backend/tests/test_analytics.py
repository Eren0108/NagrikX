import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import analytics as analytics_route
from routes import complaints as complaints_route
from routes.analytics import build_analytics_summary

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
        sb.table("notifications").delete().eq("user_email", email).execute()
        sb.table("users").delete().eq("email", email).execute()


def _register_and_login(email: str, name: str, role: str = "citizen") -> str:
    client.post("/register", json={"name": name, "email": email, "password": "test-password"})
    if role == "admin":
        get_supabase().table("users").update({"role": "admin"}).eq("email", email).execute()
    return client.post("/login", json={"email": email, "password": "test-password"}).json()["token"]


def test_build_analytics_summary_known_set_and_empty():
    now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)

    empty = build_analytics_summary([], days=7, now=now)
    assert len(empty["daily"]) == 7
    assert all(d["reported"] == 0 and d["resolved"] == 0 for d in empty["daily"])
    assert empty["avg_resolution_hours"] is None
    assert empty["email_success_rate"] is None
    assert empty["top_hotspot_category"] is None

    unresolved_only = build_analytics_summary(
        [
            {
                "category": "Garbage",
                "status": "Pending",
                "severity": "Low",
                "created_at": "2026-11-30T08:00:00+00:00",
                "resolved_at": None,
                "email_status": {"state": "failed"},
            }
        ],
        days=5,
        now=now,
    )
    assert len(unresolved_only["daily"]) == 5
    assert unresolved_only["avg_resolution_hours"] is None
    assert unresolved_only["email_success_rate"] == 0.0
    assert unresolved_only["top_hotspot_category"] == "Garbage"

    rows = [
        # Outside 7-day window (2026-11-24..2026-11-30): must be excluded
        {
            "category": "Drainage",
            "status": "Pending",
            "severity": "High",
            "created_at": "2026-11-20T10:00:00+00:00",
            "resolved_at": None,
            "email_status": {"state": "sent"},
        },
        # In window: 2 open Road Damage, 1 open Water Leakage, 1 resolved Water Leakage (4h)
        {
            "category": "Road Damage",
            "status": "Pending",
            "severity": "Medium",
            "created_at": "2026-11-28T10:00:00+00:00",
            "resolved_at": None,
            "email_status": {"state": "sent"},
        },
        {
            "category": "Road Damage",
            "status": "In Progress",
            "severity": "High",
            "created_at": "2026-11-30T09:00:00+00:00",
            "resolved_at": None,
            "email_status": {"state": "failed"},
        },
        {
            "category": "Water Leakage",
            "status": "Pending",
            "severity": "High",
            "created_at": "2026-11-30T07:00:00+00:00",
            "resolved_at": None,
            "email_status": {"state": "sent"},
        },
        {
            "category": "Water Leakage",
            "status": "Resolved",
            "severity": "High",
            "created_at": "2026-11-29T06:00:00+00:00",
            "resolved_at": "2026-11-29T10:00:00+00:00",
            "email_status": {"state": "sent"},
        },
    ]

    summary = build_analytics_summary(rows, days=7, now=now)
    by_cat = {item["category"]: item["count"] for item in summary["by_category"]}
    by_status = {item["status"]: item["count"] for item in summary["by_status"]}
    by_sev = {item["severity"]: item["count"] for item in summary["by_severity"]}

    assert by_cat == {
        "Road Damage": 2,
        "Garbage": 0,
        "Water Leakage": 2,
        "Drainage": 0,
        "Streetlight": 0,
    }
    assert by_status == {"Pending": 2, "In Progress": 1, "Resolved": 1}
    assert by_sev == {"Low": 0, "Medium": 1, "High": 3}
    assert len(summary["daily"]) == 7
    assert summary["daily"][0] == {"date": "2026-11-24", "reported": 0, "resolved": 0}
    assert summary["daily"][4] == {"date": "2026-11-28", "reported": 1, "resolved": 0}
    assert summary["daily"][5] == {"date": "2026-11-29", "reported": 1, "resolved": 1}
    assert summary["daily"][6] == {"date": "2026-11-30", "reported": 2, "resolved": 0}
    assert summary["avg_resolution_hours"] == 4.0
    assert summary["email_success_rate"] == 0.75
    assert summary["top_hotspot_category"] == "Road Damage"


def test_analytics_endpoint_auth_validation_counts_and_privacy(cleanup_state, monkeypatch):
    monkeypatch.setattr(
        complaints_route,
        "send_complaint_email",
        lambda complaint, attempts=1: {
            "state": "sent",
            "department": "Test Dept",
            "to": "demo@nagrikx.test",
            "sent_at": datetime.now(timezone.utc).isoformat(),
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

    # 401 without token
    assert client.get("/analytics").status_code == 401

    citizen_email = _unique_email("an_cit")
    admin_email = _unique_email("an_adm")
    cleanup_state["emails"].extend([citizen_email, admin_email])

    hc = {"Authorization": f"Bearer {_register_and_login(citizen_email, 'Analytics Citizen')}"}
    ha = {"Authorization": f"Bearer {_register_and_login(admin_email, 'Analytics Admin', role='admin')}"}

    # 403 for citizen
    assert client.get("/analytics", headers=hc).status_code == 403

    # 422 for invalid days
    assert client.get("/analytics", headers=ha, params={"days": 0}).status_code == 422
    assert client.get("/analytics", headers=ha, params={"days": 366}).status_code == 422

    before = client.get("/analytics", headers=ha, params={"days": 7}).json()
    assert len(before["daily"]) == 7

    unique_title = f"PrivacySecretTitle-{uuid.uuid4().hex[:6]}"
    created_ids = []
    for category in ("Road Damage", "Road Damage", "Streetlight"):
        resp = client.post(
            "/complaints",
            headers=hc,
            data={
                "title": unique_title,
                "description": "Test complaint for analytics",
                "category": category,
                "lat": "23.7957",
                "lng": "86.4304",
            },
        )
        assert resp.status_code == 201
        cid = resp.json()["id"]
        created_ids.append(cid)
        cleanup_state["complaint_ids"].append(cid)

    # Resolve the Streetlight complaint
    patch_resp = client.patch(
        f"/complaints/{created_ids[2]}",
        headers=ha,
        json={"status": "Resolved"},
    )
    assert patch_resp.status_code == 200

    after = client.get("/analytics", headers=ha, params={"days": 7}).json()
    assert set(after.keys()) == {
        "by_category",
        "by_status",
        "by_severity",
        "daily",
        "avg_resolution_hours",
        "email_success_rate",
        "top_hotspot_category",
    }
    assert len(after["daily"]) == 7

    today_str = datetime.now(timezone.utc).date().isoformat()
    before_today = next(d for d in before["daily"] if d["date"] == today_str)
    after_today = next(d for d in after["daily"] if d["date"] == today_str)
    assert after_today["reported"] == before_today["reported"] + 3
    assert after_today["resolved"] == before_today["resolved"] + 1

    before_cat = {x["category"]: x["count"] for x in before["by_category"]}
    after_cat = {x["category"]: x["count"] for x in after["by_category"]}
    assert after_cat["Road Damage"] == before_cat["Road Damage"] + 2
    assert after_cat["Streetlight"] == before_cat["Streetlight"] + 1

    before_st = {x["status"]: x["count"] for x in before["by_status"]}
    after_st = {x["status"]: x["count"] for x in after["by_status"]}
    assert after_st["Pending"] == before_st["Pending"] + 2
    assert after_st["Resolved"] == before_st["Resolved"] + 1

    assert after["avg_resolution_hours"] is not None
    assert 0.0 <= after["email_success_rate"] <= 1.0

    serialized = json.dumps(after)
    assert citizen_email not in serialized
    assert admin_email not in serialized
    assert unique_title not in serialized
    assert "23.7957" not in serialized
    assert "86.4304" not in serialized
    for cid in created_ids:
        assert cid not in serialized

    # Verify avg_resolution_hours is null through HTTP when no resolved complaints exist in window
    class _EmptyQuery:
        def select(self, *_args, **_kwargs):
            return self

        def gte(self, *_args, **_kwargs):
            return self

        def execute(self):
            class _Resp:
                data = [
                    {
                        "category": "Garbage",
                        "status": "Pending",
                        "severity": "Low",
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "resolved_at": None,
                        "email_status": {"state": "sent"},
                    }
                ]

            return _Resp()

    class _FakeSupabase:
        def table(self, _name):
            return _EmptyQuery()

    monkeypatch.setattr(analytics_route, "get_supabase", lambda: _FakeSupabase())
    no_res = client.get("/analytics", headers=ha, params={"days": 30})
    assert no_res.status_code == 200
    assert no_res.json()["avg_resolution_hours"] is None
    assert no_res.json()["top_hotspot_category"] == "Garbage"

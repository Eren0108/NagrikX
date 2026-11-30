import sys
import uuid
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes.auth import get_current_user, require_admin

# Test app mounts auth router + two guard probe routes using the exact auth dependencies
probe_app = FastAPI()
for route in app.routes:
    probe_app.router.routes.append(route)


@probe_app.get("/_probe/protected")
def probe_protected(user: dict = Depends(get_current_user)):
    return {"email": user["email"], "role": user["role"]}


@probe_app.patch("/_probe/admin")
def probe_admin(user: dict = Depends(require_admin)):
    return {"email": user["email"], "role": user["role"]}


client = TestClient(probe_app)


@pytest.fixture()
def created_emails():
    emails: list[str] = []
    yield emails
    sb = get_supabase()
    for email in emails:
        sb.table("users").delete().eq("email", email).execute()


def _unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@nagrikx.test"


def test_register_ignores_role_and_rejects_duplicate(created_emails):
    email = _unique_email("reg")
    created_emails.append(email)

    res = client.post(
        "/register",
        json={
            "name": "Citizen One",
            "email": email,
            "password": "strong-password",
            "role": "admin",
        },
    )
    assert res.status_code == 201
    assert res.json()["role"] == "citizen"

    dup = client.post(
        "/register",
        json={"name": "Citizen One", "email": email, "password": "strong-password"},
    )
    assert dup.status_code == 400
    assert "detail" in dup.json()


def test_login_returns_token_and_rejects_bad_credentials(created_emails):
    email = _unique_email("login")
    created_emails.append(email)

    client.post(
        "/register",
        json={"name": "Login User", "email": email, "password": "correct-password"},
    )

    ok = client.post("/login", json={"email": email, "password": "correct-password"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["token"]
    assert body["role"] == "citizen"
    assert body["name"] == "Login User"

    wrong_pw = client.post("/login", json={"email": email, "password": "wrong-password"})
    assert wrong_pw.status_code == 401
    assert "detail" in wrong_pw.json()

    unknown = client.post("/login", json={"email": _unique_email("missing"), "password": "any"})
    assert unknown.status_code == 401


def test_protected_routes_require_valid_token_and_admin_role(created_emails):
    assert client.get("/_probe/protected").status_code == 401
    assert (
        client.get("/_probe/protected", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )

    citizen_email = _unique_email("citizen")
    admin_email = _unique_email("admin")
    created_emails.extend([citizen_email, admin_email])

    client.post(
        "/register",
        json={"name": "Normal Citizen", "email": citizen_email, "password": "pw-citizen"},
    )
    citizen_token = client.post(
        "/login", json={"email": citizen_email, "password": "pw-citizen"}
    ).json()["token"]

    ok_protected = client.get(
        "/_probe/protected",
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert ok_protected.status_code == 200
    assert ok_protected.json()["role"] == "citizen"

    forbidden = client.patch(
        "/_probe/admin",
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert forbidden.status_code == 403

    client.post(
        "/register",
        json={"name": "Admin User", "email": admin_email, "password": "pw-admin"},
    )
    get_supabase().table("users").update({"role": "admin"}).eq("email", admin_email).execute()
    admin_login = client.post("/login", json={"email": admin_email, "password": "pw-admin"})
    assert admin_login.status_code == 200
    assert admin_login.json()["role"] == "admin"

    allowed = client.patch(
        "/_probe/admin",
        headers={"Authorization": f"Bearer {admin_login.json()['token']}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["role"] == "admin"

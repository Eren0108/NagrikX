import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main as main_module
from main import app, parse_allowed_origins

client = TestClient(app)


def test_parse_allowed_origins_trims_and_never_allows_wildcard():
    assert parse_allowed_origins(None) == ["http://localhost:5173", "http://127.0.0.1:5173"]
    assert parse_allowed_origins("  ") == ["http://localhost:5173", "http://127.0.0.1:5173"]
    assert parse_allowed_origins(" * ") == ["http://localhost:5173", "http://127.0.0.1:5173"]
    assert parse_allowed_origins(" https://app.vercel.app , * , http://localhost:5173 ") == [
        "https://app.vercel.app",
        "http://localhost:5173",
    ]


def test_health_reports_db_status_without_error_details(monkeypatch):
    resp_ok = client.get("/health")
    assert resp_ok.status_code == 200
    assert resp_ok.json() == {"status": "ok", "db": True}

    def _broken_supabase():
        raise RuntimeError("sensitive internal connection failure detail")

    monkeypatch.setattr(main_module, "get_supabase", _broken_supabase)
    resp_fail = client.get("/health")
    assert resp_fail.status_code == 200
    assert resp_fail.json() == {"status": "ok", "db": False}
    assert "sensitive" not in resp_fail.text

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.departments import DEPARTMENT_MAP, get_department


def test_get_department_test_mode_uses_test_recipient(monkeypatch):
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    monkeypatch.setenv("TEST_RECIPIENT", "demo-inbox@nagrikx.test")

    for category, meta in DEPARTMENT_MAP.items():
        res = get_department(category)
        assert res is not None
        assert res["department"] == meta["department"]
        assert res["to"] == "demo-inbox@nagrikx.test"
        assert res["to"] != meta["email"]
        assert res["test_mode"] is True


def test_get_department_live_mode_uses_department_placeholder(monkeypatch):
    monkeypatch.setenv("EMAIL_TEST_MODE", "false")
    monkeypatch.setenv("TEST_RECIPIENT", "demo-inbox@nagrikx.test")

    res = get_department("Road Damage")
    assert res == {
        "department": "Public Works Dept (Roads)",
        "to": "roads@example.gov.in",
        "test_mode": False,
    }


def test_get_department_unknown_category_returns_none(monkeypatch):
    monkeypatch.setenv("EMAIL_TEST_MODE", "true")
    assert get_department("Unknown Issue") is None

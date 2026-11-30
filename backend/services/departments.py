import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DEPARTMENT_MAP: dict[str, dict[str, str]] = {
    "Road Damage": {
        "department": "Public Works Dept (Roads)",
        "email": "roads@example.gov.in",
    },
    "Garbage": {
        "department": "Solid Waste & Sanitation Dept",
        "email": "sanitation@example.gov.in",
    },
    "Water Leakage": {
        "department": "Water Supply Board",
        "email": "water@example.gov.in",
    },
    "Drainage": {
        "department": "Stormwater & Drainage Dept",
        "email": "drainage@example.gov.in",
    },
    "Streetlight": {
        "department": "Street Lighting Dept",
        "email": "streetlights@example.gov.in",
    },
}


def is_test_mode() -> bool:
    """Return True unless EMAIL_TEST_MODE is explicitly disabled."""
    raw = os.getenv("EMAIL_TEST_MODE", "true").strip().lower()
    return raw not in {"false", "0", "no"}


def get_department(category: str) -> dict | None:
    """Resolve department name and recipient address for a complaint category."""
    entry = DEPARTMENT_MAP.get(category)
    if entry is None:
        return None

    test_mode = is_test_mode()
    if test_mode:
        recipient = os.getenv("TEST_RECIPIENT", "").strip()
        return {
            "department": entry["department"],
            "to": recipient,
            "test_mode": True,
        }

    return {
        "department": entry["department"],
        "to": entry["email"],
        "test_mode": False,
    }

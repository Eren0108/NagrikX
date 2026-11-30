import io
import json
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_supabase
from main import app
from routes import complaints as complaints_route
from services import classifier

client = TestClient(app)


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), color=(120, 130, 140)).save(buf, format="PNG")
    return buf.getvalue()


TINY_PNG = _make_png_bytes()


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


def _register_and_login(email: str, name: str) -> str:
    client.post("/register", json={"name": name, "email": email, "password": "test-password"})
    return client.post("/login", json={"email": email, "password": "test-password"}).json()["token"]


class _FakeTensorList:
    def __init__(self, items):
        self._items = items

    def tolist(self):
        return self._items


class _FakeBoxes:
    def __init__(self, detections):
        self.cls = _FakeTensorList([d[0] for d in detections])
        self.conf = _FakeTensorList([d[1] for d in detections])

    def __len__(self):
        return len(self.cls._items)


class _FakeResult:
    def __init__(self, names, detections):
        self.names = names
        self.boxes = _FakeBoxes(detections)
        self.probs = None


def test_classify_mapped_below_threshold_missing_weights_and_bad_file(cleanup_state, monkeypatch):
    # Unauthenticated -> 401
    assert (
        client.post("/classify", files={"image": ("a.png", TINY_PNG, "image/png")}).status_code
        == 401
    )

    email = _unique_email("cls")
    cleanup_state["emails"].append(email)
    headers = {"Authorization": f"Bearer {_register_and_login(email, 'Cls User')}"}

    # Bad file type rejected with 422
    bad = client.post(
        "/classify",
        headers=headers,
        files={"image": ("malware.exe", b"MZ\x90\x00", "application/x-msdownload")},
    )
    assert bad.status_code == 422

    # Missing weights file -> 503 {"detail": "Classifier model not installed"}
    monkeypatch.setenv("CLASSIFIER_WEIGHTS", "models/nonexistent-best.pt")
    monkeypatch.setattr(classifier, "_loaded_model", None)
    monkeypatch.setattr(classifier, "_loaded_weights_path", None)
    missing = client.post(
        "/classify",
        headers=headers,
        files={"image": ("road.png", TINY_PNG, "image/png")},
    )
    assert missing.status_code == 503
    assert missing.json() == {"detail": "Classifier model not installed"}

    # Missing ultralytics dependency even if a weights file exists -> 503 without import crash
    fake_weights = Path(__file__).resolve().parent / f"tmp-weights-{uuid.uuid4().hex[:6]}.pt"
    fake_weights.write_bytes(b"fake-pt")
    try:
        monkeypatch.setenv("CLASSIFIER_WEIGHTS", str(fake_weights))
        monkeypatch.setattr(classifier, "_loaded_model", None)
        monkeypatch.setattr(classifier, "_loaded_weights_path", None)
        monkeypatch.setitem(sys.modules, "ultralytics", None)
        no_ultralytics = client.post(
            "/classify",
            headers=headers,
            files={"image": ("road.png", TINY_PNG, "image/png")},
        )
        assert no_ultralytics.status_code == 503
        assert "ultralytics" in no_ultralytics.json()["detail"].lower()
    finally:
        fake_weights.unlink(missing_ok=True)

    # Mocked YOLO model returning mapped class >= 0.40
    class _MockModel:
        def __init__(self, detections):
            self._detections = detections

        def predict(self, source, verbose=False):
            return [_FakeResult({0: "pothole", 1: "dog"}, self._detections)]

    monkeypatch.setattr(
        classifier,
        "_get_model",
        lambda: (_MockModel([(1, 0.95), (0, 0.82)]), Path("models/best.pt")),
    )
    ok = client.post(
        "/classify",
        headers=headers,
        files={"image": ("road.png", TINY_PNG, "image/png")},
    )
    assert ok.status_code == 200
    assert ok.json() == {
        "category": "Road Damage",
        "confidence": 0.82,
        "label": "pothole",
        "severity_suggestion": "Medium",
    }

    # Below 0.40 threshold -> category null
    monkeypatch.setattr(
        classifier,
        "_get_model",
        lambda: (_MockModel([(0, 0.35)]), Path("models/best.pt")),
    )
    low = client.post(
        "/classify",
        headers=headers,
        files={"image": ("road.png", TINY_PNG, "image/png")},
    )
    assert low.status_code == 200
    assert low.json()["category"] is None
    assert low.json()["label"] is None
    assert low.json()["severity_suggestion"] is None


def test_create_complaint_ai_prediction_validation_and_storage(cleanup_state, monkeypatch):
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

    email = _unique_email("aipred")
    cleanup_state["emails"].append(email)
    headers = {"Authorization": f"Bearer {_register_and_login(email, 'AI Pred User')}"}

    # Invalid JSON -> 422
    bad_json = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Bad AI JSON",
            "description": "Testing invalid JSON string.",
            "category": "Road Damage",
            "lat": "23.7957",
            "lng": "86.4304",
            "ai_prediction": "{not-json",
        },
    )
    assert bad_json.status_code == 422

    # Invalid category inside ai_prediction -> 422
    bad_cat = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Bad AI category",
            "description": "Testing invalid AI category.",
            "category": "Road Damage",
            "lat": "23.7957",
            "lng": "86.4304",
            "ai_prediction": json.dumps(
                {"category": "NotACategory", "confidence": 0.9, "accepted": True}
            ),
        },
    )
    assert bad_cat.status_code == 422

    # Valid ai_prediction stored cleanly
    payload = {"category": "Road Damage", "confidence": 0.87, "accepted": True}
    good = client.post(
        "/complaints",
        headers=headers,
        data={
            "title": "Valid AI prediction",
            "description": "Pothole confirmed by user.",
            "category": "Road Damage",
            "lat": "23.7957",
            "lng": "86.4304",
            "ai_prediction": json.dumps(payload),
        },
    )
    assert good.status_code == 201
    cid = good.json()["id"]
    cleanup_state["complaint_ids"].append(cid)

    detail = client.get(f"/complaints/{cid}", headers=headers).json()
    assert detail["ai_prediction"] == payload

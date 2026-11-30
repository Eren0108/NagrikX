import io
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from services.severity import compute_severity

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_WEIGHTS_PATH = "models/best.pt"
MIN_CONFIDENCE = 0.40

CLASS_TO_CATEGORY: dict[str, str] = {
    "pothole": "Road Damage",
    "road_damage": "Road Damage",
    "road damage": "Road Damage",
    "crack": "Road Damage",
    "garbage": "Garbage",
    "trash": "Garbage",
    "waste": "Garbage",
    "litter": "Garbage",
    "water_leakage": "Water Leakage",
    "water leakage": "Water Leakage",
    "water_leak": "Water Leakage",
    "pipe_leak": "Water Leakage",
    "drainage": "Drainage",
    "blocked_drain": "Drainage",
    "drain": "Drainage",
    "streetlight": "Streetlight",
    "broken_streetlight": "Streetlight",
    "street_light": "Streetlight",
}

_loaded_model: Any = None
_loaded_weights_path: str | None = None


def _resolve_weights_path() -> Path:
    raw = os.getenv("CLASSIFIER_WEIGHTS", DEFAULT_WEIGHTS_PATH).strip() or DEFAULT_WEIGHTS_PATH
    path = Path(raw)
    if not path.is_absolute():
        path = BACKEND_DIR / path
    return path


def _get_model() -> tuple[Any | None, Path]:
    """Lazily load the YOLO model on first use. Returns (model, path) or (None, path)."""
    global _loaded_model, _loaded_weights_path
    weights_path = _resolve_weights_path()
    if not weights_path.is_file():
        return None, weights_path

    resolved_str = str(weights_path.resolve())
    if _loaded_model is None or _loaded_weights_path != resolved_str:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ImportError("Classifier library (ultralytics) is not installed") from exc

        _loaded_model = YOLO(resolved_str)
        _loaded_weights_path = resolved_str
    return _loaded_model, weights_path


def _extract_candidates(result: Any) -> list[tuple[str, float]]:
    names = getattr(result, "names", {}) or {}
    candidates: list[tuple[str, float]] = []

    boxes = getattr(result, "boxes", None)
    if boxes is not None and len(boxes) > 0:
        for cls_id, conf in zip(boxes.cls.tolist(), boxes.conf.tolist()):
            label = str(names.get(int(cls_id), cls_id))
            candidates.append((label, float(conf)))
        return candidates

    probs = getattr(result, "probs", None)
    if probs is not None:
        top1 = int(probs.top1)
        top1conf = float(probs.top1conf)
        label = str(names.get(top1, top1))
        candidates.append((label, top1conf))

    return candidates


def classify_image(image_bytes: bytes) -> dict:
    """Run YOLO inference and return mapped NagrikX category suggestion."""
    try:
        from PIL import Image

        model, _ = _get_model()
    except ImportError:
        return {
            "installed": False,
            "error": "Classifier dependencies (ultralytics) not installed",
            "category": None,
            "confidence": 0.0,
            "label": None,
            "severity_suggestion": None,
        }

    if model is None:
        return {
            "installed": False,
            "error": "Classifier model not installed",
            "category": None,
            "confidence": 0.0,
            "label": None,
            "severity_suggestion": None,
        }

    pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    results = model.predict(source=pil_img, verbose=False)

    best_category: str | None = None
    best_label: str | None = None
    best_conf = 0.0

    if results:
        for label, conf in _extract_candidates(results[0]):
            mapped = CLASS_TO_CATEGORY.get(label.strip().lower())
            if mapped and conf > best_conf:
                best_conf = conf
                best_label = label
                best_category = mapped

    if not best_category or best_conf < MIN_CONFIDENCE:
        return {
            "installed": True,
            "error": None,
            "category": None,
            "confidence": round(best_conf, 4),
            "label": None,
            "severity_suggestion": None,
        }

    return {
        "installed": True,
        "error": None,
        "category": best_category,
        "confidence": round(best_conf, 4),
        "label": best_label,
        "severity_suggestion": compute_severity(best_category, 0, 0),
    }

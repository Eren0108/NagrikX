import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import get_supabase
from routes.analytics import router as analytics_router
from routes.auth import router as auth_router
from routes.complaints import router as complaints_router
from routes.notifications import router as notifications_router

load_dotenv(Path(__file__).resolve().parent / ".env")

DEFAULT_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def parse_allowed_origins(raw_value: str | None) -> list[str]:
    """Parse comma-separated CORS origins, trimming whitespace and rejecting '*'."""
    raw = raw_value if raw_value and raw_value.strip() else DEFAULT_ALLOWED_ORIGINS
    origins = [
        origin.strip()
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    if not origins:
        return [origin.strip() for origin in DEFAULT_ALLOWED_ORIGINS.split(",")]
    return origins


allowed_origins = parse_allowed_origins(os.getenv("ALLOWED_ORIGINS"))

app = FastAPI(title="NagrikX API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analytics_router)
app.include_router(auth_router)
app.include_router(complaints_router)
app.include_router(notifications_router)


@app.get("/health")
def health():
    """Return API liveness and database connectivity status without error details."""
    db_ok = False
    try:
        sb = get_supabase()
        sb.table("complaints").select("id").limit(1).execute()
        db_ok = True
    except Exception:
        db_ok = False
    return {"status": "ok", "db": db_ok}

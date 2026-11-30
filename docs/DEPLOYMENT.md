# NagrikX — Deployment Guide

NagrikX deploys as two independent services:
- **Backend (FastAPI)** on **Render** (`backend/` root directory)
- **Frontend (React + Vite)** on **Vercel** (`frontend/` root directory)
- **Database & Storage** on **Supabase**

## Environment Variables

### Backend (`backend/.env` / Render Environment)

| Variable | Secret | Example / Default | Purpose |
|---|---|---|---|
| `SUPABASE_URL` | No | `https://your-project-ref.supabase.co` | Supabase project URL |
| `SUPABASE_SERVICE_KEY` | **Yes** | `your-supabase-service-role-key` | Supabase service role key (backend only; never put in frontend) |
| `JWT_SECRET` | **Yes** | `replace-with-a-long-random-secret` | Signing key for NagrikX JWT auth tokens |
| `ALLOWED_ORIGINS` | No | `https://your-app.vercel.app` (default local: `http://localhost:5173,http://127.0.0.1:5173`) | Comma-separated allowed CORS origins (whitespace trimmed; `*` is never used) |
| `EMAIL_TEST_MODE` | No | `true` (or `false`) | When `true`, department emails route to `TEST_RECIPIENT` |
| `TEST_RECIPIENT` | No | `your-test-inbox@example.com` | Destination inbox when `EMAIL_TEST_MODE=true` |
| `MAIL_PROVIDER` | No | `smtp` (default) or `resend` | Email transport (`resend` recommended on cloud hosts; `smtp` for local dev) |
| `RESEND_API_KEY` | **Yes** | `re_your_resend_api_key` | Resend API key when `MAIL_PROVIDER=resend` |
| `RESEND_FROM` | No | `onboarding@resend.dev` | Sender address used with Resend |
| `SMTP_HOST` | No | `smtp.gmail.com` | Local SMTP host only (`MAIL_PROVIDER=smtp`) |
| `SMTP_PORT` | No | `587` | Local SMTP port (`587` STARTTLS or `465` SSL) |
| `SMTP_USER` | No | `your-email@example.com` | Local SMTP username |
| `SMTP_PASS` | **Yes** | `your-app-password` | Local SMTP app password only (not needed when `MAIL_PROVIDER=resend`) |

### Frontend (`frontend/.env` / Vercel Environment)

| Variable | Secret | Example / Default | Purpose |
|---|---|---|---|
| `VITE_API_URL` | No | `https://your-api.onrender.com` (local: `http://127.0.0.1:8000`) | Public base URL of the deployed FastAPI backend |

## Render (Backend) Configuration

- **Root Directory:** `backend`
- **Runtime:** Python `3.11.9` (pinned in `backend/.python-version`)
- **Build Command:**
  ```bash
  pip install -r requirements.txt
  ```
  *(AI classifier weights/dependencies live separately in `backend/requirements-ai.txt` so production builds stay small; `/classify` returns HTTP `503` cleanly when they are not installed.)*
- **Start Command:**
  ```bash
  uvicorn main:app --host 0.0.0.0 --port $PORT
  ```
- **Health Check Path:** `/health` (returns `{"status": "ok", "db": true}` when Supabase is reachable, or `{"status": "ok", "db": false}` without error details on failure).

## Vercel (Frontend) Configuration

- **Root Directory:** `frontend`
- **Framework Preset:** `Vite`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured in `frontend/vercel.json` to rewrite all paths to `/index.html` so React Router routes work on page refresh.
- **Environment Variable:** Set `VITE_API_URL` to the deployed Render backend URL (also add that Vercel URL to Render's `ALLOWED_ORIGINS`).

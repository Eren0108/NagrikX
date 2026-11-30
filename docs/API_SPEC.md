# NagrikX — API Spec

Base URL (dev): `http://127.0.0.1:8000`. Auth = `Authorization: Bearer <JWT>`.
Docs UI: `/docs`.
Responses use `id` (uuid) and snake_case fields (`image_url`, `user_email`, `created_at`, `email_status`, `ai_prediction`).

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | /register | none | Body `{name, email, password}`. Always creates role `citizen`. 400 if email exists |
| POST | /login | none | Body `{email, password}` -> `{token, role, name}`. 401 on failure |
| POST | /complaints | user | Multipart: `title, description, category, lat, lng, image?`. Returns `{id, email_status: {state: "sending"}}`. Triggers email in background |
| GET | /complaints | user | Admin: all. Citizen: own. Newest first (includes `resolution_image_url`, `resolution_note`, `resolved_at`) |
| GET | /complaints/community | user | Open (`status != "Resolved"`) complaints, newest first (limit 100), optional `category` and bbox (`min_lat, max_lat, min_lng, max_lng`); public fields + `verified_by_me`, `is_mine` |
| GET | /complaints/heatmap | user | Query `category?`, `days` (1..365, default 90) -> up to 2000 `{lat, lng, weight, category}` points (includes resolved) |
| GET | /complaints/{id} | user | One complaint (includes `email_status` and resolution fields). 404 if missing |
| PATCH | /complaints/{id} | admin | Body may contain only `status`, `severity` (setting `Resolved` without photo returns a warning) |
| POST | /complaints/{id}/resolution | admin | Multipart: `image` (required, jpg/png/webp <= 5 MB), `note?` (max 500 chars). Sets `Resolved`, stores `resolution_image_url`/`resolution_note`/`resolved_at`, creates one `"resolved"` notification |
| POST | /complaints/{id}/verify | user | Increments `verifications` (one per user, once implemented) |
| POST | /complaints/{id}/resend | admin | Re-sends department email, updates `email_status` |
| GET | /dashboard/stats | user | `{total, pending, in_progress, resolved}` (scoped by role) |
| GET | /analytics | admin | Query `days` (1..365, default 30) -> aggregate `by_category`, `by_status`, `by_severity`, zero-filled `daily`, `avg_resolution_hours`, `email_success_rate`, `top_hotspot_category` (no PII/ids/coords) |
| POST | /classify | user | Multipart `image` -> `{category, confidence, severity_suggestion}` (AI phase) |
| GET | /complaints/nearby | user | Query `lat, lng, category` -> open complaints within ~50 m (duplicate check) |
| GET | /notifications | user | Own notifications only, newest first |
| POST | /notifications/{id}/read | user | Mark notification as read |

## Error conventions
401 invalid/missing token, 403 wrong role, 404 not found, 422 validation (FastAPI default).
Return `{"detail": "message"}`.

## Acceptance checks
- No token on any protected route -> 401.
- Citizen calling PATCH -> 403.
- Citizen list contains only their own complaints.
- Registering with `role` in the body does not change the role.
- Complaint without image still saves.

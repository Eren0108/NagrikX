# NagrikX — Architecture

```
React (Vite, Tailwind)  --axios-->  FastAPI  -->  Supabase Postgres
        |                              |-->  Supabase Storage (Complaint-image)
   Leaflet maps                        |-->  services/classifier.py (YOLO, later)
                                       |-->  services/departments.py + mailer.py
```

## Folder structure
```
NagrikX/
├── AGENTS.md
├── docs/
├── frontend/src/{components,pages,data,api.js,App.jsx,main.jsx}
└── backend/
    ├── main.py  database.py  requirements.txt  .env  .env.example
    ├── routes/{auth.py,complaints.py}
    └── services/{departments.py,mailer.py,severity.py,duplicates.py,classifier.py}
```

## Data model (Supabase Postgres via `supabase` Python client)
**users**: `id (uuid), name, email (unique), password (bcrypt hash), role ("citizen"|"admin"), created_at`

**complaints**:
`id (uuid), title, description, category, lat, lng, image_url (text|null), status, severity,
verifications (int), user_email, created_at (timestamptz), ai_prediction (jsonb|null),
email_status (jsonb|null: {state: "sending"|"sent"|"failed", department, to, sent_at, attempts, error|null, test_mode: bool})`

**verifications**:
`complaint_id (uuid), user_email (text), created_at` — composite primary key `(complaint_id, user_email)`, enforcing one verification per user.

**notifications**:
`id (uuid), user_email, complaint_id, type ("email_sent"|"email_failed"), message, created_at, read (bool, default false)`

## Key flows
**Submit:** frontend POST multipart -> upload image to public Supabase Storage bucket `Complaint-image` and store public URL in `complaints.image_url` -> optional AI suggestion confirmed by user
-> insert complaint with `email_status.state = "sending"` -> background send, up to 3 attempts
-> on success set `state: "sent"`, create an `"email_sent"` notification for the citizen, and send
them a short confirmation email; on final failure set `state: "failed"` and create an
`"email_failed"` notification. Never create the `"sent"` notification before the send succeeds.

**Department email:** `get_department(category)` -> build `report.json` (id, title, category,
severity, description, lat/lng, Google Maps link, reporter, timestamp, AI prediction) -> download
or read the image bytes from `image_url` / Storage -> write data into the email body and attach JSON + photo -> send. Subject:
`[NagrikX #<last6 of id>] <category> - <severity> severity`. When `test_mode` is `true`, the
notification message must state it was delivered to the demo test inbox, not to the real department.

**Severity (rule-based):** base score by category + verifications + days pending -> Low/Medium/High.

**Duplicate check:** same category within ~50 m (Haversine) in non-resolved complaints ->
ask user "Is this the same issue?" before saving.

## Config (`.env`, never committed)
`SUPABASE_URL, SUPABASE_SERVICE_KEY` (service role, backend only — never in frontend), `JWT_SECRET, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, EMAIL_TEST_MODE, TEST_RECIPIENT`
Frontend: `VITE_API_URL`.

## Security and deployment notes
- Auth stays custom in FastAPI (bcrypt password hashes + JWT expiring in 1 day) against the `users` table. Admin routes check role server-side.
- Validate upload type (jpg/png/webp) and size (e.g. 5 MB) before uploading to Storage.
- CORS allows only the known frontend origins.
- Render free tier blocks outbound SMTP: in production send mail through an HTTP email API
  (Resend or Brevo). Only `mailer.py` changes. Supabase Storage (`Complaint-image`) handles
  persistent image hosting, replacing local disk uploads and Cloudinary.
- Deploy: frontend Vercel, backend Render, DB & Storage Supabase.

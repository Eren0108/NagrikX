# NagrikX — Task Checklist

Work on one task at a time. Each task has a verify step. Commit after each milestone.

## Phase 1: Setup
- [ ] 1.1 Create folders, `.gitignore`, README, push to GitHub -> verify: repo visible on GitHub
- [ ] 1.2 Vite React + Tailwind + dependencies in `frontend/` -> verify: `npm run dev` shows page

## Phase 2: Frontend with mock data
- [ ] 2.1 Routing, Navbar, theme toggle -> verify: all routes open
- [ ] 2.2 Landing page -> verify: all sections render, CTA navigates
- [ ] 2.3 Login/Register UI -> verify: validation messages work
- [ ] 2.4 Citizen dashboard -> verify: stats match mock data
- [ ] 2.5 Report page with Leaflet map and GPS button -> verify: pin moves, coordinates update
- [ ] 2.6 Admin dashboard -> verify: changing status updates the UI
- [ ] 2.7 Notification UI (MOCK)

## Phase 3: Backend
- [ ] 3.1 FastAPI + Supabase connection -> verify: insert and read a test row
- [ ] 3.2 Register/login with JWT -> verify: acceptance checks in API_SPEC.md
- [ ] 3.3 Complaint CRUD + image upload + stats -> verify: tested in `/docs`
- [ ] 3.4 Connect frontend to API page by page -> verify: full flow works in browser

## Phase 4: Department email (test mode)
- [ ] 4.1 `departments.py` mapping with test-mode override
- [ ] 4.2 `mailer.py` with report.json and photo attachments
- [ ] 4.3 Background send on create, `email_status` saved, Resend endpoint
- [ ] 4.4 notifications collection + endpoints
- [ ] 4.5 retry + failed state
- [ ] 4.6 citizen confirmation email
- [ ] verify: submit complaint -> email arrives in TEST_RECIPIENT with both attachments

## Phase 5: AI
- [ ] 5.1 Rule-based severity (`severity.py`) -> verify: unit tests for 3 cases
- [ ] 5.2 Duplicate detection (`/complaints/nearby`) -> verify: two close reports trigger prompt
- [ ] 5.3 YOLO classifier (`/classify`) using a model trained on civic data -> verify: sample images return category + confidence; frontend shows a confirmable suggestion

## Phase 6: Extra features
- [ ] 6.1 Community verification button
- [ ] 6.2 Heatmap (leaflet.heat)
- [ ] 6.3 Before/after resolution photos
- [ ] 6.4 Analytics charts (Recharts)

## Phase 7: Deploy
- [ ] 7.1 Backend on Render, email via HTTP API
- [ ] 7.2 Frontend on Vercel with `VITE_API_URL`
- [ ] 7.3 Dhanbad demo data seeded, README with screenshots

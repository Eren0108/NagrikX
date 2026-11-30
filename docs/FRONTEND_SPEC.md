# NagrikX — Frontend Spec

Stack: React, Vite, Tailwind CSS (v4 via `@tailwindcss/vite`), React Router, Lucide React,
Leaflet + react-leaflet, axios. Import `leaflet/dist/leaflet.css` in `main.jsx`.

## Design direction
Premium SaaS dashboard: clean layout, professional typography, subtle animations, light and
dark mode, sidebar navigation, responsive mobile layout. Think Linear-style dashboards meeting
a civic-tech product. Category colours must stay consistent across cards, map pins, and charts.

## Pages and routes
| Route | Page | Contents |
|---|---|---|
| / | Landing | Hero, report CTA, how it works, features, stats, footer |
| /login, /register | Auth | Forms with validation. No role picker |
| /dashboard | Citizen dashboard | Stat cards (total/pending/in progress/resolved), recent complaints, "Report an issue" button |
| /community | Community feed | Open complaints map (category-coloured pins + optional Heatmap overlay with category/days controls) + cards with "Confirm this issue" ("Your report" on own) |
| /report | Report complaint | Image upload with preview, description, category select, "use my GPS" button, Leaflet map with draggable pin, submit + progress card |
| /admin | Admin dashboard | Stats, Analytics charts (days selector 7/30/90/365, category bar, status donut, reported vs resolved line, 3 summary cards), category breakdown, Hotspots heatmap card, complaints table, status/severity controls, "Mark resolved with photo" modal, email state + Resend button for failed ones |

Protect `/dashboard`, `/community`, `/report`, `/admin` with route guards (admin route requires role `admin`).

## Notifications & email status
- After submit on `/report`, show a progress card: `Submitted -> Emailing department -> Sent`. Poll `GET /complaints/{id}` every 3 seconds, up to 30 seconds.
- Bell icon in `Navbar` with an unread count and a dropdown list of notifications.
- On complaint cards and detail, show the email status badge and `"Sent to <department> at <time>"`, plus side-by-side Before / After resolution photos, note, and date when resolved.
- Admin table shows email state and a `Resend` button for failed ones.

## Components
Navbar, Sidebar, StatCard, AnalyticsSection, ComplaintCard, StatusBadge, SeverityBadge, CategorySelect,
MapPicker, HeatmapLayer, ComplaintTable, ProtectedRoute, ThemeToggle.

## Phase A: mock data
Use `src/data/mockData.js` with ~12 Dhanbad complaints across all five categories and statuses.
Every button and nav link must work. No fake backend calls. Label mocks clearly.

## Phase B: real API
Create `src/api.js` (axios, base URL from `import.meta.env.VITE_API_URL`, attach token from
localStorage). Replace mock data one page at a time: Login, dashboards, Report, admin PATCH.
Show loading and error states.

## Done means
`npm run dev` runs with no console errors, all five pages reachable, layout works at 375 px width.

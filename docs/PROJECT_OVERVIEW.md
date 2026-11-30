# NagrikX — Project Overview

**Tagline:** Report. Track. Resolve.

NagrikX is a civic complaint platform. A citizen photographs a problem (pothole, garbage,
water leak, blocked drain, broken streetlight), the app captures GPS location, AI suggests the
category and severity, and the complaint is routed by email to the responsible department
with the data attached. Citizens track status; admins manage and resolve.

## Users
- **Citizen:** registers, reports, tracks own complaints, verifies others' complaints.
- **Admin:** sees all complaints, updates status/severity, resends department emails, views analytics.

## Demo context
College demo in the Dhanbad region. Seed realistic Dhanbad data (approx. centre 23.7957 N, 86.4304 E).
Categories (exact strings, used everywhere): `Road Damage`, `Garbage`, `Water Leakage`, `Drainage`, `Streetlight`.
Statuses: `Pending`, `In Progress`, `Resolved`. Severity: `Low`, `Medium`, `High`.

## Core features (MVP)
1. Register/login (JWT), citizen and admin roles
2. Report complaint: photo, description, category, GPS, map pin
3. Citizen dashboard and admin dashboard with status management
4. Automatic department email with `report.json` and the photo attached
5. Citizen notification (in-app and confirmation email) once the department email has been sent

## Advanced features (after MVP works)
AI category suggestion (YOLO), duplicate detection (distance + category), rule-based severity,
community verification, heatmap, before/after resolution photos, analytics charts.

## Out of scope
Real payments, mobile native apps, live government integration, social features.

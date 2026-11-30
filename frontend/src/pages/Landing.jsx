import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Camera,
  CheckCircle2,
  Mail,
  MapPin,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { CATEGORIES, CATEGORY_CONFIG, STATUSES } from '../constants/categories'
import { MOCK_COMPLAINTS } from '../data/mockData'

const [, IN_PROGRESS, RESOLVED] = STATUSES

const STEPS = [
  {
    step: '01',
    title: 'Snap & Pin Location',
    detail:
      'Upload a photo of the civic issue, capture your GPS coordinates, or fine-tune the pin on the Dhanbad map.',
    icon: Camera,
  },
  {
    step: '02',
    title: 'Categorize & Route',
    detail:
      'Confirm the issue category and submit. NagrikX packages report.json and the photo for the responsible department.',
    icon: Mail,
  },
  {
    step: '03',
    title: 'Track & Resolve',
    detail:
      'Follow live progress from Pending to Resolved while municipal admins update severity and verify fixes.',
    icon: CheckCircle2,
  },
]

const FEATURES = [
  {
    title: 'Interactive GPS Pinning',
    detail: 'One-tap browser geolocation paired with a draggable Leaflet map centred on Dhanbad.',
    icon: MapPin,
  },
  {
    title: 'Department Email Routing',
    detail: 'Automated dispatch attaches structured report.json metadata and the site photo.',
    icon: Mail,
  },
  {
    title: 'AI-Assisted Triage',
    detail: 'Suggested category and rule-based severity that citizens confirm before submission.',
    icon: Sparkles,
  },
  {
    title: 'Role-Scoped Dashboards',
    detail: 'Citizens track their own filings; municipal admins manage status, severity, and resends.',
    icon: ShieldCheck,
  },
]

export default function Landing() {
  const totalCount = MOCK_COMPLAINTS.length
  const inProgressCount = MOCK_COMPLAINTS.filter((c) => c.status === IN_PROGRESS).length
  const resolvedCount = MOCK_COMPLAINTS.filter((c) => c.status === RESOLVED).length

  const stats = [
    { label: 'Sample Reports (Dhanbad)', value: totalCount },
    { label: IN_PROGRESS, value: inProgressCount },
    { label: 'Resolved Issues', value: resolvedCount },
    { label: 'Civic Categories', value: CATEGORIES.length },
  ]

  return (
    <div className="flex flex-col">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200/80 bg-white dark:border-slate-800/80 dark:bg-slate-950">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 -top-24 h-72 bg-gradient-to-b from-indigo-500/10 via-sky-500/5 to-transparent dark:from-indigo-500/15"
        />
        <div className="relative mx-auto max-w-6xl px-4 py-16 sm:py-24">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50/80 px-3 py-1 text-xs font-medium text-indigo-700 dark:border-indigo-900 dark:bg-indigo-950/60 dark:text-indigo-300">
              <MapPin className="h-3.5 w-3.5" />
              Dhanbad Civic Operations • Report. Track. Resolve.
            </span>

            <h1 className="mt-6 text-3xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
              Faster civic resolution, from street photo to department desk.
            </h1>

            <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-400">
              NagrikX lets citizens photograph potholes, garbage, water leaks, blocked drains, or
              broken streetlights, pin the exact GPS location, and track resolution in real time.
            </p>

            <div className="mt-8 flex flex-col items-stretch justify-center gap-3 sm:flex-row sm:items-center">
              <Link
                to="/report"
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
              >
                Report an Issue
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/dashboard"
                className="inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Open Dashboard
              </Link>
            </div>

            <div className="mt-10 flex flex-wrap items-center justify-center gap-2">
              {CATEGORIES.map((category) => (
                <span
                  key={category}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${CATEGORY_CONFIG[category].badgeClass}`}
                >
                  <span className={`h-2 w-2 rounded-full ${CATEGORY_CONFIG[category].dotClass}`} />
                  {category}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Stats (// MOCK Dhanbad dataset) */}
      <section className="mx-auto w-full max-w-6xl px-4 py-12">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Dhanbad Snapshot (Mock Demo Data)
          </h2>
        </div>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {stats.map((item) => (
            <div
              key={item.label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
            >
              <p className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
                {item.value}
              </p>
              <p className="mt-1 text-xs font-medium text-slate-600 sm:text-sm dark:text-slate-400">
                {item.label}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto w-full max-w-6xl px-4 py-12">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            How NagrikX works
          </h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Three straightforward steps from spotting an issue to closing the ticket.
          </p>
        </div>
        <div className="mt-8 grid grid-cols-1 gap-5 md:grid-cols-3">
          {STEPS.map((item) => {
            const Icon = item.icon
            return (
              <div
                key={item.step}
                className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs transition hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-800"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950/70 dark:text-indigo-400">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="font-mono text-xs font-semibold text-slate-400">
                    {item.step}
                  </span>
                </div>
                <h3 className="mt-4 text-base font-semibold text-slate-900 dark:text-white">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {item.detail}
                </p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Features */}
      <section className="mx-auto w-full max-w-6xl px-4 py-12">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Built for transparent civic action
          </h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            Designed to keep citizens informed and municipal teams accountable.
          </p>
        </div>
        <div className="mt-8 grid grid-cols-1 gap-5 sm:grid-cols-2">
          {FEATURES.map((feature) => {
            const Icon = feature.icon
            return (
              <div
                key={feature.title}
                className="flex gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
              >
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                  <Icon className="h-5 w-5" />
                </span>
                <div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                    {feature.title}
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                    {feature.detail}
                  </p>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-8 border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-slate-900 dark:text-white">NagrikX</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Report. Track. Resolve. • Dhanbad Civic Demo
            </p>
          </div>
          <div className="flex flex-wrap gap-4 text-xs font-medium text-slate-600 dark:text-slate-400">
            <Link to="/report" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Report Issue
            </Link>
            <Link to="/dashboard" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Dashboard
            </Link>
            <Link to="/login" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Login
            </Link>
            <Link to="/register" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Register
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}

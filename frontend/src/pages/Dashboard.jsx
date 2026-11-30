import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  FileText,
  Loader2,
  PlusCircle,
  RefreshCw,
} from 'lucide-react'
import api, { getApiError } from '../api'
import { useAuth } from '../auth'
import ComplaintCard from '../components/ComplaintCard'
import Sidebar from '../components/Sidebar'
import StatCard from '../components/StatCard'
import { STATUSES } from '../constants/categories'

const [PENDING, IN_PROGRESS, RESOLVED] = STATUSES

export default function Dashboard() {
  const { user } = useAuth()
  const [complaints, setComplaints] = useState([])
  const [stats, setStats] = useState({ total: 0, pending: 0, in_progress: 0, resolved: 0 })
  const [statusFilter, setStatusFilter] = useState('All')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [complaintsRes, statsRes] = await Promise.all([
        api.get('/complaints'),
        api.get('/dashboard/stats'),
      ])
      setComplaints(complaintsRes.data)
      setStats(statsRes.data)
    } catch (err) {
      setError(getApiError(err, 'Failed to load complaints.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const filteredComplaints = useMemo(() => {
    if (statusFilter === 'All') return complaints
    return complaints.filter((c) => c.status === statusFilter)
  }, [complaints, statusFilter])

  function handleComplaintUpdated(id, patch) {
    setComplaints((prev) => prev.map((item) => (item.id === id ? { ...item, ...patch } : item)))
  }

  return (
    <Sidebar>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {user?.role === 'admin' ? 'All Complaints Overview' : 'My Complaints'}
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Signed in as {user?.email}. Track submitted civic issues across Dhanbad.
            </p>
          </div>

          <Link
            to="/report"
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700"
          >
            <PlusCircle className="h-4 w-4" />
            Report an Issue
          </Link>
        </div>

        {/* Stat cards */}
        <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
          <StatCard label="Total Reports" value={stats.total} icon={FileText} />
          <StatCard
            label={PENDING}
            value={stats.pending}
            icon={Clock}
            accentClass="text-amber-600 dark:text-amber-400"
          />
          <StatCard
            label={IN_PROGRESS}
            value={stats.in_progress}
            icon={Loader2}
            accentClass="text-sky-600 dark:text-sky-400"
          />
          <StatCard
            label={RESOLVED}
            value={stats.resolved}
            icon={CheckCircle2}
            accentClass="text-emerald-600 dark:text-emerald-400"
          />
        </div>

        {error && (
          <div
            role="alert"
            className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300"
          >
            <span className="inline-flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </span>
            <button
              type="button"
              onClick={fetchData}
              className="inline-flex items-center gap-1 rounded-md border border-rose-300 bg-white px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-50 dark:border-rose-700 dark:bg-slate-900 dark:text-rose-300"
            >
              <RefreshCw className="h-3 w-3" />
              Retry
            </button>
          </div>
        )}

        {/* Filter bar */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-slate-900 dark:text-white">
            Recent Complaints ({filteredComplaints.length})
          </h2>
          <div className="flex flex-wrap gap-1.5">
            {['All', ...STATUSES].map((status) => {
              const active = statusFilter === status
              function handleComplaintUpdated(id, patch) {
    setComplaints((prev) => prev.map((item) => (item.id === id ? { ...item, ...patch } : item)))
  }

  return (
                <button
                  key={status}
                  type="button"
                  onClick={() => setStatusFilter(status)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'border-indigo-600 bg-indigo-600 text-white'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
                  }`}
                >
                  {status}
                </button>
              )
            })}
          </div>
        </div>

        {/* Complaints list */}
        {loading ? (
          <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-10 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Loading complaints...
          </div>
        ) : filteredComplaints.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900">
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
              No complaints match this filter yet.
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Report an issue around Dhanbad to see it tracked here.
            </p>
            <Link
              to="/report"
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700"
            >
              <PlusCircle className="h-4 w-4" />
              Report an Issue
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {filteredComplaints.map((complaint) => (
              <ComplaintCard
                key={complaint.id}
                complaint={complaint}
                currentUserEmail={user?.email}
                onComplaintUpdated={handleComplaintUpdated}
              />
            ))}
          </div>
        )}
      </div>
    </Sidebar>
  )
}

import { useCallback, useEffect, useMemo, useState } from 'react'
import { MapContainer, TileLayer } from 'react-leaflet'
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  Clock,
  FileText,
  Flame,
  Loader2,
  RefreshCw,
  Search,
  Upload,
  X,
} from 'lucide-react'
import api, { getApiError } from '../api'
import AnalyticsSection from '../components/AnalyticsSection'
import ComplaintTable from '../components/ComplaintTable'
import HeatmapLayer from '../components/HeatmapLayer'
import Sidebar from '../components/Sidebar'
import StatCard from '../components/StatCard'
import { CATEGORIES, CATEGORY_CONFIG, STATUSES } from '../constants/categories'
import { DHANBAD_CENTER } from '../data/mockData'

const [PENDING, IN_PROGRESS, RESOLVED] = STATUSES
const HOTSPOT_DAYS_OPTIONS = [7, 30, 90, 365]
const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_IMAGE_BYTES = 5 * 1024 * 1024
const MAX_NOTE_CHARS = 500

export default function Admin() {
  const [complaints, setComplaints] = useState([])
  const [heatPoints, setHeatPoints] = useState([])
  const [heatDays, setHeatDays] = useState(90)
  const [analytics, setAnalytics] = useState(null)
  const [analyticsDays, setAnalyticsDays] = useState(30)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')
  const [query, setQuery] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [statusFilter, setStatusFilter] = useState('All')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [resolutionTarget, setResolutionTarget] = useState(null)
  const [resolutionFile, setResolutionFile] = useState(null)
  const [resolutionPreview, setResolutionPreview] = useState('')
  const [resolutionNote, setResolutionNote] = useState('')
  const [resolutionError, setResolutionError] = useState('')
  const [resolving, setResolving] = useState(false)

  const fetchComplaints = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/complaints')
      setComplaints(data)
    } catch (err) {
      setError(getApiError(err, 'Failed to load complaints.'))
    } finally {
      setLoading(false)
    }
  }, [])

  const fetchHotspots = useCallback(async () => {
    try {
      const { data } = await api.get('/complaints/heatmap', { params: { days: heatDays } })
      setHeatPoints(Array.isArray(data) ? data : [])
    } catch {
      setHeatPoints([])
    }
  }, [heatDays])

  const fetchAnalytics = useCallback(async () => {
    setAnalyticsLoading(true)
    setAnalyticsError('')
    try {
      const { data } = await api.get('/analytics', { params: { days: analyticsDays } })
      setAnalytics(data)
    } catch (err) {
      setAnalyticsError(getApiError(err, 'Failed to load analytics.'))
      setAnalytics(null)
    } finally {
      setAnalyticsLoading(false)
    }
  }, [analyticsDays])

  useEffect(() => {
    fetchComplaints()
  }, [fetchComplaints])

  useEffect(() => {
    fetchHotspots()
  }, [fetchHotspots])

  useEffect(() => {
    fetchAnalytics()
  }, [fetchAnalytics])

  const hotspotLatLngs = useMemo(
    () => heatPoints.map((p) => [p.lat, p.lng, p.weight]),
    [heatPoints],
  )

  const stats = useMemo(
    () => ({
      total: complaints.length,
      pending: complaints.filter((c) => c.status === PENDING).length,
      inProgress: complaints.filter((c) => c.status === IN_PROGRESS).length,
      resolved: complaints.filter((c) => c.status === RESOLVED).length,
    }),
    [complaints],
  )

  const categoryBreakdown = useMemo(() => {
    const total = complaints.length || 1
    return CATEGORIES.map((category) => {
      const count = complaints.filter((c) => c.category === category).length
      return {
        category,
        count,
        pct: Math.round((count / total) * 100),
        hex: CATEGORY_CONFIG[category].hex,
      }
    })
  }, [complaints])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return complaints.filter((c) => {
      if (categoryFilter !== 'All' && c.category !== categoryFilter) return false
      if (statusFilter !== 'All' && c.status !== statusFilter) return false
      if (!q) return true
      const reporter = (c.user_email || c.user || '').toLowerCase()
      return (
        c.title.toLowerCase().includes(q) ||
        c.id.toLowerCase().includes(q) ||
        reporter.includes(q)
      )
    })
  }, [complaints, categoryFilter, statusFilter, query])

  async function handleUpdate(id, patch) {
    setBusyId(id)
    setError('')
    try {
      const { data } = await api.patch(`/complaints/${id}`, patch)
      setComplaints((prev) => prev.map((item) => (item.id === id ? data : item)))
      setNotice(
        data.warning
          ? `Updated complaint #${id.slice(-6)}. ${data.warning}`
          : `Updated complaint #${id.slice(-6)}.`,
      )
      fetchAnalytics()
    } catch (err) {
      setError(getApiError(err, 'Failed to update complaint.'))
    } finally {
      setBusyId(null)
    }
  }

  function openResolutionModal(complaint) {
    if (resolutionPreview) URL.revokeObjectURL(resolutionPreview)
    setResolutionTarget(complaint)
    setResolutionFile(null)
    setResolutionPreview('')
    setResolutionNote(complaint.resolution_note || '')
    setResolutionError('')
  }

  function closeResolutionModal() {
    if (resolving) return
    if (resolutionPreview) URL.revokeObjectURL(resolutionPreview)
    setResolutionTarget(null)
    setResolutionFile(null)
    setResolutionPreview('')
    setResolutionNote('')
    setResolutionError('')
  }

  function handleResolutionFileChange(e) {
    const file = e.target.files?.[0]
    if (!file) return
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setResolutionError('Please select a JPG, PNG, or WEBP image.')
      e.target.value = ''
      return
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setResolutionError('Image must be 5 MB or smaller.')
      e.target.value = ''
      return
    }
    if (resolutionPreview) URL.revokeObjectURL(resolutionPreview)
    setResolutionError('')
    setResolutionFile(file)
    setResolutionPreview(URL.createObjectURL(file))
  }

  async function handleSubmitResolution(e) {
    e.preventDefault()
    if (!resolutionTarget) return
    if (!resolutionFile) {
      setResolutionError('Please attach an after-repair photo.')
      return
    }
    const trimmedNote = resolutionNote.trim()
    if (trimmedNote.length > MAX_NOTE_CHARS) {
      setResolutionError(`Resolution note must be ${MAX_NOTE_CHARS} characters or fewer.`)
      return
    }

    setResolving(true)
    setResolutionError('')
    setError('')
    try {
      const formData = new FormData()
      formData.append('image', resolutionFile)
      if (trimmedNote) {
        formData.append('note', trimmedNote)
      }
      const { data } = await api.post(`/complaints/${resolutionTarget.id}/resolution`, formData)
      setComplaints((prev) => prev.map((item) => (item.id === data.id ? data : item)))
      setNotice(`Marked complaint #${data.id.slice(-6)} resolved with photo.`)
      fetchHotspots()
      fetchAnalytics()
      if (resolutionPreview) URL.revokeObjectURL(resolutionPreview)
      setResolutionTarget(null)
      setResolutionFile(null)
      setResolutionPreview('')
      setResolutionNote('')
    } catch (err) {
      setResolutionError(getApiError(err, 'Failed to upload resolution photo.'))
    } finally {
      setResolving(false)
    }
  }

  async function handleResend(id) {
    setBusyId(id)
    setError('')
    try {
      const { data } = await api.post(`/complaints/${id}/resend`)
      setComplaints((prev) =>
        prev.map((item) =>
          item.id === id ? { ...item, email_status: data.email_status || data } : item,
        ),
      )
      setNotice(`Resent department email for #${id.slice(-6)}.`)
    } catch (err) {
      setError(getApiError(err, 'Resend is not available yet (Phase 4).'))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <Sidebar>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              Admin Console
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Manage complaint status, severity, and department email delivery across Dhanbad.
            </p>
          </div>

          <button
            type="button"
            onClick={() => {
              fetchComplaints()
              fetchHotspots()
              fetchAnalytics()
            }}
            disabled={loading}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-60 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {notice && (
          <div className="rounded-lg border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-medium text-indigo-800 dark:border-indigo-800/60 dark:bg-indigo-950/50 dark:text-indigo-200">
            {notice}
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
          <StatCard label="Total Complaints" value={stats.total} icon={FileText} />
          <StatCard
            label={PENDING}
            value={stats.pending}
            icon={Clock}
            accentClass="text-amber-600 dark:text-amber-400"
          />
          <StatCard
            label={IN_PROGRESS}
            value={stats.inProgress}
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

        {/* Analytics */}
        <AnalyticsSection
          days={analyticsDays}
          onDaysChange={setAnalyticsDays}
          analytics={analytics}
          loading={analyticsLoading}
          error={analyticsError}
        />

        {/* Category breakdown */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Category Breakdown
          </h2>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {categoryBreakdown.map((item) => (
              <div key={item.category} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700 dark:text-slate-200">
                    {item.category}
                  </span>
                  <span className="font-mono text-slate-500 dark:text-slate-400">
                    {item.count}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{ width: `${item.pct}%`, backgroundColor: item.hex }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Hotspots */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Flame className="h-4 w-4 text-orange-600 dark:text-orange-400" />
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Hotspots ({heatPoints.length} reports)
              </h2>
            </div>
            <select
              aria-label="Hotspots window days"
              value={heatDays}
              onChange={(e) => setHeatDays(Number(e.target.value))}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            >
              {HOTSPOT_DAYS_OPTIONS.map((d) => (
                <option key={d} value={d}>
                  Last {d} days
                </option>
              ))}
            </select>
          </div>
          <div className="mt-3 overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
            <MapContainer
              center={[DHANBAD_CENTER.lat, DHANBAD_CENTER.lng]}
              zoom={12}
              scrollWheelZoom={true}
              className="z-0 h-64 w-full"
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <HeatmapLayer points={hotspotLatLngs} enabled />
            </MapContainer>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by title, ID, or reporter email..."
              className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            />
          </div>

          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Filter by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <option value="All">All Categories</option>
              {CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <option value="All">All Statuses</option>
              {STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Table */}
        {loading ? (
          <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-10 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Loading complaints...
          </div>
        ) : (
          <ComplaintTable
            complaints={filtered}
            busyId={busyId}
            onUpdate={handleUpdate}
            onResend={handleResend}
            onOpenResolution={openResolutionModal}
          />
        )}
      </div>

      {resolutionTarget && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="resolution-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-xs"
        >
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2
                  id="resolution-modal-title"
                  className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white"
                >
                  <Camera className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                  Mark resolved with photo
                </h2>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                  #{resolutionTarget.id.slice(-6)} · {resolutionTarget.title}
                </p>
              </div>
              <button
                type="button"
                onClick={closeResolutionModal}
                disabled={resolving}
                aria-label="Close resolution modal"
                className="rounded-lg p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSubmitResolution} className="mt-4 space-y-4">
              {resolutionTarget.image_url && (
                <div>
                  <p className="mb-1.5 text-xs font-medium text-slate-600 dark:text-slate-300">
                    Before photo (citizen report)
                  </p>
                  <img
                    src={resolutionTarget.image_url}
                    alt={`Before: ${resolutionTarget.title}`}
                    className="h-32 w-full rounded-lg border border-slate-200 object-cover dark:border-slate-800"
                  />
                </div>
              )}

              <div>
                <label
                  htmlFor="resolution-photo-input"
                  className="mb-1.5 block text-xs font-medium text-slate-700 dark:text-slate-200"
                >
                  After photo (JPG, PNG, or WEBP, max 5 MB)
                </label>
                <label
                  htmlFor="resolution-photo-input"
                  className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-center transition hover:border-emerald-400 hover:bg-emerald-50/40 dark:border-slate-700 dark:bg-slate-950 dark:hover:border-emerald-700"
                >
                  <Upload className="h-5 w-5 text-slate-400" />
                  <span className="mt-1.5 text-xs font-medium text-slate-700 dark:text-slate-200">
                    {resolutionFile ? resolutionFile.name : 'Choose after-repair photo'}
                  </span>
                  <span className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">
                    Sets status to Resolved and notifies the citizen
                  </span>
                  <input
                    id="resolution-photo-input"
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleResolutionFileChange}
                    className="sr-only"
                  />
                </label>

                {resolutionPreview && (
                  <img
                    src={resolutionPreview}
                    alt="After photo preview"
                    className="mt-3 h-40 w-full rounded-lg border border-emerald-200 object-cover dark:border-emerald-900/60"
                  />
                )}
              </div>

              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label
                    htmlFor="resolution-note-input"
                    className="text-xs font-medium text-slate-700 dark:text-slate-200"
                  >
                    Resolution note (optional)
                  </label>
                  <span className="text-[11px] text-slate-400">
                    {resolutionNote.trim().length}/{MAX_NOTE_CHARS}
                  </span>
                </div>
                <textarea
                  id="resolution-note-input"
                  rows={3}
                  maxLength={MAX_NOTE_CHARS}
                  value={resolutionNote}
                  onChange={(e) => setResolutionNote(e.target.value)}
                  placeholder="Describe the repair completed..."
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 outline-none focus:border-emerald-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                />
              </div>

              {resolutionError && (
                <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{resolutionError}</span>
                </div>
              )}

              <div className="flex items-center justify-end gap-2 pt-1">
                <button
                  type="button"
                  onClick={closeResolutionModal}
                  disabled={resolving}
                  className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-60 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={resolving}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white transition hover:bg-emerald-700 disabled:opacity-60"
                >
                  {resolving ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Uploading...
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Upload &amp; mark resolved
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </Sidebar>
  )
}

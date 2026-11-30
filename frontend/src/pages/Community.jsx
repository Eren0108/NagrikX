import { useCallback, useEffect, useMemo, useState } from 'react'
import L from 'leaflet'
import { MapContainer, Marker, Popup, TileLayer } from 'react-leaflet'
import { AlertCircle, Flame, Loader2, RefreshCw } from 'lucide-react'
import api, { getApiError } from '../api'
import ComplaintCard from '../components/ComplaintCard'
import HeatmapLayer from '../components/HeatmapLayer'
import Sidebar from '../components/Sidebar'
import { CATEGORIES, CATEGORY_CONFIG } from '../constants/categories'
import { DHANBAD_CENTER } from '../data/mockData'

const DAY_OPTIONS = [7, 30, 90, 365]

function createCategoryIcon(color) {
  return L.divIcon({
    className: '',
    iconSize: [24, 32],
    iconAnchor: [12, 32],
    html: `<svg width="24" height="32" viewBox="0 0 28 36" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M14 0C6.268 0 0 6.268 0 14C0 24.5 14 36 14 36C14 36 28 24.5 28 14C28 6.268 21.732 0 14 0Z" fill="${color}" stroke="#ffffff" stroke-width="2"/>
      <circle cx="14" cy="14" r="5" fill="#ffffff"/>
    </svg>`,
  })
}

export default function Community() {
  const [complaints, setComplaints] = useState([])
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [showHeatmap, setShowHeatmap] = useState(false)
  const [heatDays, setHeatDays] = useState(90)
  const [heatPoints, setHeatPoints] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchCommunity = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = categoryFilter !== 'All' ? { category: categoryFilter } : undefined
      const { data } = await api.get('/complaints/community', { params })
      setComplaints(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(getApiError(err, 'Failed to load community feed.'))
    } finally {
      setLoading(false)
    }
  }, [categoryFilter])

  const fetchHeatmap = useCallback(async () => {
    if (!showHeatmap) return
    try {
      const params = {
        days: heatDays,
        ...(categoryFilter !== 'All' ? { category: categoryFilter } : {}),
      }
      const { data } = await api.get('/complaints/heatmap', { params })
      setHeatPoints(Array.isArray(data) ? data : [])
    } catch {
      setHeatPoints([])
    }
  }, [showHeatmap, heatDays, categoryFilter])

  useEffect(() => {
    fetchCommunity()
  }, [fetchCommunity])

  useEffect(() => {
    fetchHeatmap()
  }, [fetchHeatmap])

  const heatmapLatLngs = useMemo(
    () => heatPoints.map((p) => [p.lat, p.lng, p.weight]),
    [heatPoints],
  )

  function handleComplaintUpdated(id, patch) {
    setComplaints((prev) => prev.map((item) => (item.id === id ? { ...item, ...patch } : item)))
  }

  return (
    <Sidebar>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              Community Feed
            </h1>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Open civic reports across Dhanbad. Confirm active issues near you.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowHeatmap((prev) => !prev)}
              aria-pressed={showHeatmap}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                showHeatmap
                  ? 'border-orange-500 bg-orange-50 text-orange-700 dark:border-orange-700 dark:bg-orange-950/60 dark:text-orange-300'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800'
              }`}
            >
              <Flame className="h-3.5 w-3.5" />
              Heatmap
            </button>

            <select
              aria-label="Heatmap window days"
              value={heatDays}
              onChange={(e) => setHeatDays(Number(e.target.value))}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
            >
              {DAY_OPTIONS.map((d) => (
                <option key={d} value={d}>
                  Last {d} days
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => {
                fetchCommunity()
                fetchHeatmap()
              }}
              disabled={loading}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-60 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {/* Category filters */}
        <div className="flex flex-wrap gap-1.5">
          {['All', ...CATEGORIES].map((cat) => {
            const active = categoryFilter === cat
            const cfg = CATEGORY_CONFIG[cat]
            return (
              <button
                key={cat}
                type="button"
                onClick={() => setCategoryFilter(cat)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                  active
                    ? 'border-indigo-600 bg-indigo-600 text-white'
                    : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
                }`}
              >
                {cfg && <span className={`h-2 w-2 rounded-full ${cfg.dotClass}`} />}
                {cat}
              </button>
            )
          })}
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
              onClick={fetchCommunity}
              className="rounded-md border border-rose-300 bg-white px-2.5 py-1 text-xs font-semibold text-rose-700 dark:border-rose-700 dark:bg-slate-900 dark:text-rose-300"
            >
              Retry
            </button>
          </div>
        )}

        {/* Map */}
        <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
          <MapContainer
            center={[DHANBAD_CENTER.lat, DHANBAD_CENTER.lng]}
            zoom={12}
            scrollWheelZoom={true}
            className="z-0 h-72 w-full sm:h-80"
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <HeatmapLayer points={heatmapLatLngs} enabled={showHeatmap} />
            {complaints.map((c) => {
              const color = CATEGORY_CONFIG[c.category]?.hex || '#4F46E5'
              return (
                <Marker
                  key={c.id}
                  position={[c.lat, c.lng]}
                  icon={createCategoryIcon(color)}
                >
                  <Popup>
                    <div className="space-y-1 text-xs">
                      <p className="font-semibold text-slate-900">{c.title}</p>
                      <p className="text-slate-600">
                        {c.category} • {c.status} • {c.severity}
                      </p>
                      <p className="text-slate-500">
                        Confirmations: {c.verifications ?? 0}
                      </p>
                    </div>
                  </Popup>
                </Marker>
              )
            })}
          </MapContainer>
        </div>

        {/* Cards */}
        {loading ? (
          <div className="flex items-center justify-center rounded-xl border border-slate-200 bg-white p-10 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Loading community reports...
          </div>
        ) : complaints.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
            No open complaints found for this category.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {complaints.map((complaint) => (
              <ComplaintCard
                key={complaint.id}
                complaint={complaint}
                onComplaintUpdated={handleComplaintUpdated}
              />
            ))}
          </div>
        )}
      </div>
    </Sidebar>
  )
}

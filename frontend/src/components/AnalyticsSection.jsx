import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertCircle, BarChart3, Clock, Flame, Loader2, MailCheck } from 'lucide-react'
import { CATEGORY_CONFIG } from '../constants/categories'
import StatCard from './StatCard'

const DAYS_OPTIONS = [7, 30, 90, 365]

const STATUS_COLORS = {
  Pending: '#D97706',
  'In Progress': '#0284C7',
  Resolved: '#059669',
}

function formatResolutionTime(hours) {
  if (hours === null || hours === undefined) return '—'
  if (hours >= 24) return `${(hours / 24).toFixed(1)} d`
  return `${hours.toFixed(1)} hrs`
}

function EmptyChartState() {
  return (
    <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50/70 text-xs font-medium text-slate-500 dark:border-slate-800 dark:bg-slate-950/40 dark:text-slate-400">
      No data yet
    </div>
  )
}

export default function AnalyticsSection({ days, onDaysChange, analytics, loading, error }) {
  const byCategory = analytics?.by_category || []
  const byStatus = analytics?.by_status || []
  const daily = analytics?.daily || []

  const hasCategoryData = byCategory.some((item) => item.count > 0)
  const nonZeroStatuses = byStatus.filter((item) => item.count > 0)
  const hasDailyData = daily.some((item) => item.reported > 0 || item.resolved > 0)
  const hasAnyData = hasCategoryData || nonZeroStatuses.length > 0 || hasDailyData

  const emailRateDisplay =
    analytics?.email_success_rate === null || analytics?.email_success_rate === undefined
      ? '—'
      : `${Math.round(analytics.email_success_rate * 100)}%`

  const topHotspot = analytics?.top_hotspot_category || 'None'

  return (
    <section
      aria-label="Analytics"
      className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Analytics (Last {days} days)
          </h2>
        </div>

        <select
          aria-label="Analytics window days"
          value={days}
          onChange={(e) => onDaysChange(Number(e.target.value))}
          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
        >
          {DAYS_OPTIONS.map((d) => (
            <option key={d} value={d}>
              Last {d} days
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex h-48 items-center justify-center rounded-lg border border-slate-200 bg-slate-50/50 text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-950/40 dark:text-slate-400">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          Loading analytics...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard
              label="Avg Resolution Time"
              value={formatResolutionTime(analytics?.avg_resolution_hours)}
              icon={Clock}
              accentClass="text-sky-600 dark:text-sky-400"
            />
            <StatCard
              label="Email Success Rate"
              value={emailRateDisplay}
              icon={MailCheck}
              accentClass="text-emerald-600 dark:text-emerald-400"
            />
            <StatCard
              label="Top Hotspot Category"
              value={topHotspot}
              icon={Flame}
              accentClass="text-orange-600 dark:text-orange-400"
            />
          </div>

          {!hasAnyData ? (
            <EmptyChartState />
          ) : (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  By Category
                </h3>
                {hasCategoryData ? (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={byCategory}
                        margin={{ top: 8, right: 12, left: -12, bottom: 8 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke="#94a3b8"
                          strokeOpacity={0.25}
                        />
                        <XAxis
                          dataKey="category"
                          tick={{ fontSize: 11, fill: '#64748b' }}
                          interval={0}
                          angle={-15}
                          textAnchor="end"
                          height={44}
                        />
                        <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                        <Tooltip />
                        <Bar dataKey="count" name="Complaints" radius={[6, 6, 0, 0]}>
                          {byCategory.map((entry) => (
                            <Cell
                              key={entry.category}
                              fill={CATEGORY_CONFIG[entry.category]?.hex || '#6366f1'}
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <EmptyChartState />
                )}
              </div>

              <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  By Status
                </h3>
                {nonZeroStatuses.length > 0 ? (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={nonZeroStatuses}
                          dataKey="count"
                          nameKey="status"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={82}
                          paddingAngle={2}
                        >
                          {nonZeroStatuses.map((entry) => (
                            <Cell
                              key={entry.status}
                              fill={STATUS_COLORS[entry.status] || '#64748b'}
                            />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend wrapperStyle={{ fontSize: '12px' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <EmptyChartState />
                )}
              </div>

              <div className="rounded-lg border border-slate-200 p-4 lg:col-span-2 dark:border-slate-800">
                <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Reported vs Resolved Per Day
                </h3>
                {hasDailyData ? (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={daily}
                        margin={{ top: 8, right: 12, left: -12, bottom: 8 }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          stroke="#94a3b8"
                          strokeOpacity={0.25}
                        />
                        <XAxis
                          dataKey="date"
                          tickFormatter={(value) => String(value).slice(5)}
                          minTickGap={18}
                          tick={{ fontSize: 11, fill: '#64748b' }}
                        />
                        <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#64748b' }} />
                        <Tooltip />
                        <Legend wrapperStyle={{ fontSize: '12px' }} />
                        <Line
                          type="monotone"
                          dataKey="reported"
                          name="Reported"
                          stroke="#4f46e5"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="resolved"
                          name="Resolved"
                          stroke="#059669"
                          strokeWidth={2}
                          dot={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <EmptyChartState />
                )}
              </div>
            </div>
          )}
        </>
      )}
    </section>
  )
}

import { Camera, RefreshCw } from 'lucide-react'
import { CATEGORY_CONFIG, SEVERITIES, STATUSES } from '../constants/categories'
import EmailStatusBadge from './EmailStatusBadge'
import SeverityBadge from './SeverityBadge'
import StatusBadge from './StatusBadge'

function formatSentAt(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString('en-IN', {
      day: 'numeric',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}

export default function ComplaintTable({
  complaints,
  busyId,
  onUpdate,
  onResend,
  onOpenResolution,
}) {
  if (complaints.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
        No complaints match the current filters.
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm dark:divide-slate-800">
          <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:bg-slate-950 dark:text-slate-400">
            <tr>
              <th className="px-4 py-3">Complaint</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Severity</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Department Email</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {complaints.map((c) => {
              const cat = CATEGORY_CONFIG[c.category]
              const email = c.email_status
              const state = email?.state || 'sending'
              const reporter = c.user_email || c.user
              const isBusy = busyId === c.id

              return (
                <tr
                  key={c.id}
                  className="align-top transition hover:bg-slate-50/70 dark:hover:bg-slate-800/40"
                >
                  <td className="min-w-56 px-4 py-3.5">
                    <p className="font-medium text-slate-900 dark:text-white">{c.title}</p>
                    <p className="mt-0.5 font-mono text-xs text-slate-500 dark:text-slate-400">
                      {c.id.slice(-6)} • {reporter}
                    </p>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                        cat?.badgeClass || ''
                      }`}
                    >
                      <span className={`h-2 w-2 rounded-full ${cat?.dotClass || 'bg-slate-400'}`} />
                      {c.category}
                    </span>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <div className="flex flex-col gap-1.5">
                      <SeverityBadge severity={c.severity} />
                      <select
                        aria-label={`Severity for ${c.title}`}
                        value={c.severity}
                        disabled={isBusy}
                        onChange={(e) => onUpdate(c.id, { severity: e.target.value })}
                        className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-800 outline-none focus:border-indigo-500 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
                      >
                        {SEVERITIES.map((sev) => (
                          <option key={sev} value={sev}>
                            {sev}
                          </option>
                        ))}
                      </select>
                    </div>
                  </td>

                  <td className="whitespace-nowrap px-4 py-3.5">
                    <div className="flex flex-col gap-1.5">
                      <StatusBadge status={c.status} />
                      <select
                        aria-label={`Status for ${c.title}`}
                        value={c.status}
                        disabled={isBusy}
                        onChange={(e) => onUpdate(c.id, { status: e.target.value })}
                        className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-800 outline-none focus:border-indigo-500 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
                      >
                        {STATUSES.map((st) => (
                          <option key={st} value={st}>
                            {st}
                          </option>
                        ))}
                      </select>
                      {onOpenResolution && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => onOpenResolution(c)}
                          className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] font-medium text-emerald-700 transition hover:bg-emerald-100 disabled:opacity-60 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300 dark:hover:bg-emerald-950/70"
                        >
                          <Camera className="h-3 w-3" />
                          {c.resolution_image_url
                            ? 'Update resolution photo'
                            : 'Mark resolved with photo'}
                        </button>
                      )}
                    </div>
                  </td>

                  <td className="min-w-48 px-4 py-3.5">
                    <div className="flex flex-col items-start gap-1.5">
                      <EmailStatusBadge emailStatus={email} />
                      <span className="text-[11px] text-slate-500 dark:text-slate-400">
                        {state === 'sent' &&
                          `Sent to ${email.department || 'department'} at ${formatSentAt(email.sent_at)}`}
                        {state === 'sending' &&
                          `Queued (${email?.department || c.category})`}
                        {state === 'failed' &&
                          `${email?.error || 'Delivery failed'} (${email?.attempts || 1} attempts)`}
                      </span>
                      {state === 'failed' && onResend && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => onResend(c.id)}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          <RefreshCw className="h-3 w-3" />
                          Resend
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

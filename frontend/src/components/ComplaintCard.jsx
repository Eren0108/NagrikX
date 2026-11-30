import { useState } from 'react'
import { Calendar, CheckCircle, ChevronDown, ChevronUp, MapPin, ThumbsUp } from 'lucide-react'
import api from '../api'
import { CATEGORY_CONFIG, STATUSES } from '../constants/categories'
import EmailStatusBadge from './EmailStatusBadge'
import SeverityBadge from './SeverityBadge'
import StatusBadge from './StatusBadge'

const [, , RESOLVED] = STATUSES

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  } catch {
    return iso
  }
}

function formatDateTime(iso) {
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

function EmailSummaryLine({ emailStatus }) {
  if (!emailStatus) return null
  const dept = emailStatus.department || 'department'
  if (emailStatus.state === 'sent') {
    return (
      <span>
        Sent to {dept} at {formatDateTime(emailStatus.sent_at)}
        {emailStatus.test_mode ? ' (demo inbox)' : ''}
      </span>
    )
  }
  if (emailStatus.state === 'failed') {
    return (
      <span className="text-rose-600 dark:text-rose-400">
        Delivery failed to {dept} ({emailStatus.attempts ?? 1} attempts)
      </span>
    )
  }
  return <span>Queued for {dept}...</span>
}

export default function ComplaintCard({ complaint, currentUserEmail, onComplaintUpdated }) {
  const [expanded, setExpanded] = useState(false)
  const [verifying, setVerifying] = useState(false)

  const catStyle = CATEGORY_CONFIG[complaint.category]
  const imageSrc = complaint.image_url || complaint.image
  const createdAt = complaint.created_at || complaint.created
  const isOwner = Boolean(
    complaint.is_mine || (currentUserEmail && complaint.user_email === currentUserEmail),
  )
  const isResolved = complaint.status === RESOLVED
  const verifiedByMe = Boolean(complaint.verified_by_me)
  const canVerify = !isOwner && !isResolved && !verifiedByMe

  async function handleVerify() {
    if (!canVerify || verifying) return
    setVerifying(true)
    try {
      const { data } = await api.post(`/complaints/${complaint.id}/verify`)
      onComplaintUpdated?.(complaint.id, {
        verifications: data.verifications,
        severity: data.severity || complaint.severity,
        verified_by_me: true,
      })
    } catch (err) {
      if (err?.response?.status === 400) {
        onComplaintUpdated?.(complaint.id, { verified_by_me: true })
      }
    } finally {
      setVerifying(false)
    }
  }

  const verifyControl = (
    <div className="flex items-center gap-2">
      <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 dark:text-slate-300">
        <CheckCircle className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
        {complaint.verifications ?? 0}
      </span>
      {isOwner ? (
        <span className="inline-flex items-center rounded-md border border-slate-200 bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
          Your report
        </span>
      ) : verifiedByMe ? (
        <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:border-emerald-800/60 dark:bg-emerald-950/50 dark:text-emerald-300">
          You confirmed this
        </span>
      ) : canVerify ? (
        <button
          type="button"
          onClick={handleVerify}
          disabled={verifying}
          className="inline-flex items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700 transition hover:bg-indigo-100 disabled:opacity-60 dark:border-indigo-800/60 dark:bg-indigo-950/50 dark:text-indigo-300 dark:hover:bg-indigo-900/60"
        >
          <ThumbsUp className="h-3 w-3" />
          {verifying ? 'Confirming...' : 'Confirm this issue'}
        </button>
      ) : null}
    </div>
  )

  return (
    <article className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
              catStyle?.badgeClass || ''
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${catStyle?.dotClass || 'bg-slate-400'}`} />
            {complaint.category}
          </span>
          <div className="flex flex-wrap items-center gap-1.5">
            <SeverityBadge severity={complaint.severity} />
            <StatusBadge status={complaint.status} />
          </div>
        </div>

        <h3 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
          {complaint.title}
        </h3>
        {complaint.description && (
          <p
            className={`mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-400 ${
              expanded ? '' : 'line-clamp-2'
            }`}
          >
            {complaint.description}
          </p>
        )}

        {(isResolved || complaint.resolution_image_url || complaint.resolved_at) ? (
          <div className="mt-3 space-y-2 rounded-lg border border-emerald-200 bg-emerald-50/50 p-2.5 dark:border-emerald-900/50 dark:bg-emerald-950/20">
            {(imageSrc || complaint.resolution_image_url) && (
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                    Before
                  </p>
                  {imageSrc ? (
                    <img
                      src={imageSrc}
                      alt={`Before: ${complaint.title}`}
                      className="h-32 w-full rounded-md border border-slate-200 object-cover dark:border-slate-800"
                    />
                  ) : (
                    <div className="flex h-32 items-center justify-center rounded-md border border-dashed border-slate-300 bg-white/60 px-2 text-center text-[11px] text-slate-400 dark:border-slate-700 dark:bg-slate-900/40">
                      No before photo
                    </div>
                  )}
                </div>
                <div>
                  <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">
                    After
                  </p>
                  {complaint.resolution_image_url ? (
                    <img
                      src={complaint.resolution_image_url}
                      alt={`After: ${complaint.title}`}
                      className="h-32 w-full rounded-md border border-emerald-200 object-cover dark:border-emerald-900/60"
                    />
                  ) : (
                    <div className="flex h-32 items-center justify-center rounded-md border border-dashed border-emerald-200 bg-white/60 px-2 text-center text-[11px] text-slate-400 dark:border-emerald-900/50 dark:bg-slate-900/40">
                      No after photo attached
                    </div>
                  )}
                </div>
              </div>
            )}
            {(complaint.resolution_note || complaint.resolved_at) && (
              <div className="space-y-0.5 text-xs text-slate-700 dark:text-slate-300">
                {complaint.resolved_at && (
                  <p className="font-medium text-emerald-800 dark:text-emerald-300">
                    Resolved on {formatDateTime(complaint.resolved_at)}
                  </p>
                )}
                {complaint.resolution_note && (
                  <p className="text-slate-600 dark:text-slate-400">
                    {complaint.resolution_note}
                  </p>
                )}
              </div>
            )}
          </div>
        ) : (
          imageSrc && (
            <img
              src={imageSrc}
              alt={complaint.title}
              className="mt-3 h-36 w-full rounded-lg border border-slate-200 object-cover dark:border-slate-800"
            />
          )
        )}

        {complaint.email_status && (
          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
            <EmailStatusBadge emailStatus={complaint.email_status} />
            <EmailSummaryLine emailStatus={complaint.email_status} />
          </div>
        )}

        {expanded && (
          <div className="mt-3 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
            <p>
              <span className="font-medium text-slate-800 dark:text-slate-200">ID:</span>{' '}
              <span className="font-mono">{complaint.id}</span>
            </p>
            {complaint.email_status?.department && (
              <p>
                <span className="font-medium text-slate-800 dark:text-slate-200">Department:</span>{' '}
                {complaint.email_status.department}
              </p>
            )}
            {complaint.email_status?.to && (
              <p>
                <span className="font-medium text-slate-800 dark:text-slate-200">Recipient:</span>{' '}
                {complaint.email_status.to}{' '}
                {complaint.email_status.test_mode ? '(demo test inbox)' : ''}
              </p>
            )}
            {complaint.email_status?.attempts !== undefined && (
              <p>
                <span className="font-medium text-slate-800 dark:text-slate-200">Attempts:</span>{' '}
                {complaint.email_status.attempts}
              </p>
            )}
            {complaint.email_status?.error && (
              <p className="text-rose-600 dark:text-rose-400">
                <span className="font-medium">Error:</span> {complaint.email_status.error}
              </p>
            )}
            {complaint.resolved_at && (
              <p>
                <span className="font-medium text-slate-800 dark:text-slate-200">Resolved:</span>{' '}
                {formatDateTime(complaint.resolved_at)}
              </p>
            )}
            {complaint.resolution_note && (
              <p>
                <span className="font-medium text-slate-800 dark:text-slate-200">
                  Resolution note:
                </span>{' '}
                {complaint.resolution_note}
              </p>
            )}
            <div className="flex items-center justify-between border-t border-slate-200 pt-2 dark:border-slate-800">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                Community verification
              </span>
              {verifyControl}
            </div>
          </div>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
        <span className="inline-flex items-center gap-1">
          <MapPin className="h-3.5 w-3.5" />
          {Number(complaint.lat).toFixed(4)}, {Number(complaint.lng).toFixed(4)}
        </span>
        <div className="flex flex-wrap items-center gap-3">
          {verifyControl}
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5" />
            {formatDate(createdAt)}
          </span>
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex items-center gap-0.5 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
          >
            {expanded ? (
              <>
                Hide <ChevronUp className="h-3.5 w-3.5" />
              </>
            ) : (
              <>
                Details <ChevronDown className="h-3.5 w-3.5" />
              </>
            )}
          </button>
        </div>
      </div>
    </article>
  )
}

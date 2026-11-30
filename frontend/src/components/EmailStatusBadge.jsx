import { AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react'

const STATE_STYLES = {
  sending: {
    label: 'Emailing dept...',
    cls: 'border-sky-200 bg-sky-50 text-sky-800 dark:border-sky-800/60 dark:bg-sky-950/60 dark:text-sky-300',
    Icon: Loader2,
    spin: true,
  },
  sent: {
    label: 'Email sent',
    cls: 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/60 dark:text-emerald-300',
    Icon: CheckCircle2,
    spin: false,
  },
  failed: {
    label: 'Email failed',
    cls: 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800/60 dark:bg-rose-950/60 dark:text-rose-300',
    Icon: AlertTriangle,
    spin: false,
  },
}

export default function EmailStatusBadge({ emailStatus }) {
  const state = emailStatus?.state || 'sending'
  const cfg = STATE_STYLES[state] || STATE_STYLES.sending
  const Icon = cfg.Icon

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${cfg.cls}`}
    >
      <Icon className={`h-3 w-3 ${cfg.spin ? 'animate-spin' : ''}`} />
      {cfg.label}
    </span>
  )
}

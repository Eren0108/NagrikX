import { SEVERITY_CLASSES } from '../constants/categories'

export default function SeverityBadge({ severity }) {
  const cls =
    SEVERITY_CLASSES[severity] ||
    'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700'

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${cls}`}
    >
      {severity}
    </span>
  )
}

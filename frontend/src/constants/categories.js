// Single source of truth for NagrikX domain strings and colour-blind-friendly palette (Okabe-Ito derived)

export const CATEGORIES = [
  'Road Damage',
  'Garbage',
  'Water Leakage',
  'Drainage',
  'Streetlight',
]

export const STATUSES = ['Pending', 'In Progress', 'Resolved']

export const SEVERITIES = ['Low', 'Medium', 'High']

export const DEFAULT_STATUS = STATUSES[0]
export const DEFAULT_SEVERITY = SEVERITIES[1]

export const CATEGORY_CONFIG = {
  'Road Damage': {
    hex: '#D55E00',
    badgeClass:
      'bg-orange-50 text-orange-800 border-orange-200 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800/60',
    dotClass: 'bg-[#D55E00]',
  },
  Garbage: {
    hex: '#009E73',
    badgeClass:
      'bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/60',
    dotClass: 'bg-[#009E73]',
  },
  'Water Leakage': {
    hex: '#0072B2',
    badgeClass:
      'bg-sky-50 text-sky-800 border-sky-200 dark:bg-sky-950/60 dark:text-sky-300 dark:border-sky-800/60',
    dotClass: 'bg-[#0072B2]',
  },
  Drainage: {
    hex: '#CC79A7',
    badgeClass:
      'bg-fuchsia-50 text-fuchsia-800 border-fuchsia-200 dark:bg-fuchsia-950/60 dark:text-fuchsia-300 dark:border-fuchsia-800/60',
    dotClass: 'bg-[#CC79A7]',
  },
  Streetlight: {
    hex: '#E69F00',
    badgeClass:
      'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/60',
    dotClass: 'bg-[#E69F00]',
  },
}

export const STATUS_CLASSES = {
  Pending:
    'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/60',
  'In Progress':
    'bg-sky-50 text-sky-800 border-sky-200 dark:bg-sky-950/60 dark:text-sky-300 dark:border-sky-800/60',
  Resolved:
    'bg-emerald-50 text-emerald-800 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/60',
}

export const SEVERITY_CLASSES = {
  Low: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  Medium:
    'bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/60',
  High: 'bg-rose-50 text-rose-800 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800/60',
}

import { CATEGORIES, CATEGORY_CONFIG } from '../constants/categories'

export default function CategorySelect({ value, onChange, error }) {
  return (
    <div>
      <span className="block text-sm font-medium text-slate-700 dark:text-slate-200">
        Category
      </span>
      <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {CATEGORIES.map((category) => {
          const selected = value === category
          const cfg = CATEGORY_CONFIG[category]
          return (
            <button
              key={category}
              type="button"
              onClick={() => onChange(category)}
              aria-pressed={selected}
              className={`flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm font-medium transition ${
                selected
                  ? 'border-indigo-600 bg-indigo-50/70 text-indigo-900 ring-2 ring-indigo-600/20 dark:border-indigo-500 dark:bg-indigo-950/60 dark:text-indigo-200'
                  : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300 dark:hover:bg-slate-900'
              }`}
            >
              <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${cfg.dotClass}`} />
              <span>{category}</span>
            </button>
          )
        })}
      </div>
      {error && (
        <p className="mt-1.5 text-xs font-medium text-rose-600 dark:text-rose-400">{error}</p>
      )}
    </div>
  )
}

import { NavLink } from 'react-router-dom'
import { Globe, LayoutDashboard, PlusCircle, ShieldAlert } from 'lucide-react'
import { useAuth } from '../auth'

function linkClasses({ isActive }) {
  return `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
    isActive
      ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300'
      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/80 dark:hover:text-white'
  }`
}

export default function Sidebar({ children }) {
  const { user } = useAuth()

  const items = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/community', label: 'Community', icon: Globe },
    { to: '/report', label: 'Report Issue', icon: PlusCircle },
    ...(user?.role === 'admin'
      ? [{ to: '/admin', label: 'Admin Console', icon: ShieldAlert }]
      : []),
  ]

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 lg:flex-row lg:py-8">
      <aside className="w-full shrink-0 lg:w-56">
        <div className="rounded-xl border border-slate-200 bg-white p-2 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <nav aria-label="Workspace navigation" className="flex flex-row gap-1 overflow-x-auto lg:flex-col">
            {items.map((item) => {
              const Icon = item.icon
              return (
                <NavLink key={item.to} to={item.to} className={linkClasses}>
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="whitespace-nowrap">{item.label}</span>
                </NavLink>
              )
            })}
          </nav>
        </div>
      </aside>

      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}

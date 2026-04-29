import { Outlet, NavLink } from 'react-router-dom'
import { LayoutDashboard, FileText, PlusCircle, MessageSquare, Activity, RefreshCw, LogOut, User } from 'lucide-react'
import clsx from 'clsx'
import { useAuth } from '../context/AuthContext'

const NAV = [
  { to: '/dashboard', label: 'Dashboard',   icon: LayoutDashboard },
  { to: '/claims',    label: 'Claims',       icon: FileText },
  { to: '/submit',    label: 'Submit Claim', icon: PlusCircle },
  { to: '/chat',      label: 'AI Assistant', icon: MessageSquare },
  { to: '/sync',      label: 'OD Sync',      icon: RefreshCw },
]

const ROLE_BADGE: Record<string, string> = {
  admin:  'bg-purple-500/20 text-purple-300',
  biller: 'bg-blue-500/20 text-blue-300',
  viewer: 'bg-gray-500/20 text-gray-400',
}

function UserMenu() {
  const { user, signOut } = useAuth()
  if (!user) return null

  return (
    <div className="px-4 py-3 border-t border-slate-700">
      <div className="flex items-center gap-2 mb-2">
        <div className="w-7 h-7 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0">
          <User size={13} className="text-white" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-white text-xs font-medium truncate">{user.name}</p>
          <p className="text-slate-500 text-xs truncate">{user.email}</p>
        </div>
      </div>
      <div className="flex items-center justify-between">
        <span className={clsx('text-xs px-2 py-0.5 rounded font-medium', ROLE_BADGE[user.role] ?? ROLE_BADGE.viewer)}>
          {user.role}
        </span>
        <button
          onClick={signOut}
          className="flex items-center gap-1 text-slate-500 hover:text-white text-xs transition-colors"
        >
          <LogOut size={13} /> Sign out
        </button>
      </div>
    </div>
  )
}

export default function Layout() {
  return (
    <div className="flex h-screen bg-gray-50">
      <aside className="w-64 bg-slate-900 flex flex-col fixed inset-y-0 left-0 z-10">
        <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-700">
          <Activity className="text-blue-400" size={22} />
          <div>
            <p className="text-white font-semibold text-sm leading-tight">Dental Billing</p>
            <p className="text-blue-400 text-xs">Graph RAG</p>
          </div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-white',
                )
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-3 border-t border-slate-700">
          <p className="text-slate-500 text-xs">Neo4j + OpenAI GPT-4o</p>
          <p className="text-slate-600 text-xs">v0.1.0 · Phase 1</p>
        </div>
        <UserMenu />
      </aside>

      <div className="flex-1 ml-64 flex flex-col min-h-screen overflow-auto">
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

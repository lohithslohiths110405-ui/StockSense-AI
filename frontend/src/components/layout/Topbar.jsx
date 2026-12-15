import { Bell, Menu } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

function Topbar({ onMenu, sidebarOpen }) {
  const { user } = useAuth()
  const location = useLocation()
  const pageTitle = {
    '/dashboard': 'Dashboard',
    '/stocks': 'Stock Explorer',
    '/watchlist': 'Watchlist',
    '/predictions': 'Predictions',
    '/profile': 'Profile',
  }[location.pathname] || 'Workspace'
  return (
    <header className="app-topbar sticky top-0 z-10 flex h-20 items-center justify-between border-b px-4 sm:px-8">
      <button type="button" className="rounded-xl p-2 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden" onClick={onMenu} aria-label="Open navigation" aria-expanded={sidebarOpen}><Menu size={22} /></button>
      <div className="min-w-0 flex-1 pr-2 sm:flex-none">
        <p className="truncate text-xs font-semibold text-slate-100 sm:text-sm">{pageTitle}</p>
        <p className="hidden text-[11px] text-slate-500 sm:block">Market intelligence workspace</p>
      </div>
      <div className="flex items-center gap-4">
        <button type="button" className="rounded-xl p-2 text-slate-500 hover:bg-slate-800 hover:text-cyan-300" aria-label="Notifications"><Bell size={18} /></button>
        <div className="flex items-center gap-3 border-l border-slate-800 pl-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-400/10 text-xs font-bold text-emerald-300">{user?.full_name?.trim().charAt(0).toUpperCase() || 'A'}</div>
          <div className="hidden max-w-48 text-left sm:block"><p className="truncate text-xs font-semibold text-slate-100">{user?.full_name || 'Analyst'}</p><p className="truncate text-[11px] text-slate-500">{user?.email || 'Workspace'}</p></div>
        </div>
      </div>
    </header>
  )
}

export default Topbar

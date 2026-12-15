import { NavLink } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { BarChart3, Bookmark, Gauge, LineChart, Settings, UserRound, X, LogOut } from 'lucide-react'

const links = [
  { to: '/dashboard', label: 'Dashboard', icon: Gauge },
  { to: '/stocks', label: 'Stock Explorer', icon: LineChart },
  { to: '/watchlist', label: 'My Watchlist', icon: Bookmark },
  { to: '/predictions', label: 'Prediction History', icon: BarChart3 },
]

function Sidebar({ open, onClose }) {
  const { logout } = useAuth()
  return (
    <aside className={`app-sidebar fixed inset-y-0 left-0 z-30 flex w-72 flex-col border-r px-5 py-6 transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
      <div className="flex items-center justify-between px-2">
        <NavLink to="/dashboard" className="flex items-center gap-3" onClick={onClose} aria-label="StockSense AI dashboard">
          <span className="app-brand-mark rounded-xl bg-emerald-400/10 p-2 text-emerald-400"><BarChart3 size={21} /></span>
          <span className="text-sm font-bold tracking-[0.12em] text-white">STOCKSENSE <span className="text-emerald-400">AI</span></span>
        </NavLink>
        <button type="button" className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-slate-800 hover:text-white lg:hidden" onClick={onClose} aria-label="Close navigation"><X size={20} /></button>
      </div>
      <div className="mt-12">
        <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600">Workspace</p>
        <nav className="space-y-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} onClick={onClose} className={({ isActive }) => `app-nav-link relative flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium ${isActive ? 'app-nav-link--active bg-emerald-400/10 text-emerald-300' : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100'}`}>
              <Icon size={18} /> {label}
            </NavLink>
          ))}
        </nav>
      </div>
      <div className="mt-auto">
        <NavLink to="/profile" onClick={onClose} className={({ isActive }) => `app-nav-link relative flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium ${isActive ? 'app-nav-link--active bg-emerald-400/10 text-emerald-300' : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100'}`}>
          <UserRound size={18} /> Profile
        </NavLink>
        <button type="button" className="app-nav-link flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium text-slate-500 hover:bg-slate-800/60 hover:text-slate-300">
          <Settings size={18} /> Settings
        </button>
        <button type="button" onClick={() => { logout(); onClose() }} className="app-nav-link flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium text-slate-400 hover:bg-slate-800/60 hover:text-slate-100">
          <LogOut size={18} /> Logout
        </button>
        <div className="mt-5 border-t border-slate-800 pt-5 text-xs text-slate-500">
          <BarChart3 size={15} className="mb-2" />
          Market intelligence workspace
        </div>
      </div>
    </aside>
  )
}

export default Sidebar

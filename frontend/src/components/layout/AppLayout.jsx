import { useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'
import Topbar from './Topbar'

function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  return (
    <div className="app-shell flex min-h-screen bg-slate-950">
      {sidebarOpen && <button className="app-navigation-backdrop fixed inset-0 z-20 bg-slate-950/75 backdrop-blur-sm lg:hidden" onClick={() => setSidebarOpen(false)} aria-label="Close navigation overlay" />}
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="app-workspace min-w-0 flex-1">
        <Topbar sidebarOpen={sidebarOpen} onMenu={() => setSidebarOpen(true)} />
        <main className="app-content mx-auto max-w-[1440px] px-4 py-6 sm:px-8 sm:py-8 lg:px-10">
          <div className="ui-page-enter" key={location.pathname}><Outlet /></div>
        </main>
      </div>
    </div>
  )
}

export default AppLayout

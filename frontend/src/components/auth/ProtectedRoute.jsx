import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

function ProtectedRoute() {
  const { initializing, isAuthenticated } = useAuth()
  const location = useLocation()
  if (initializing) return <div className="flex min-h-screen items-center justify-center bg-slate-950 text-sm text-slate-400"><span className="mr-3 h-4 w-4 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-300" />Checking authentication...</div>
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace state={{ from: location }} />
}

export default ProtectedRoute

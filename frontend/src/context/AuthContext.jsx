import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import api, { TOKEN_KEY } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [initializing, setInitializing] = useState(true)

  useEffect(() => {
    const token = window.localStorage.getItem(TOKEN_KEY)
    if (!token) {
      setInitializing(false)
      return
    }
    api.get('/auth/me').then(({ data }) => setUser(data)).catch(() => {
      window.localStorage.removeItem(TOKEN_KEY)
      setUser(null)
    }).finally(() => setInitializing(false))
  }, [])

  useEffect(() => {
    const handleUnauthorized = () => setUser(null)
    window.addEventListener('stocksense:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('stocksense:unauthorized', handleUnauthorized)
  }, [])

  async function login(credentials) {
    const { data } = await api.post('/auth/login', credentials)
    window.localStorage.setItem(TOKEN_KEY, data.access_token)
    setUser(data.user)
  }

  async function register(payload) {
    await api.post('/auth/register', payload)
    await login({ identifier: payload.email, password: payload.password })
  }

  function logout() {
    window.localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }

  const value = useMemo(() => ({ user, initializing, isAuthenticated: Boolean(user), login, register, logout }), [user, initializing])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}

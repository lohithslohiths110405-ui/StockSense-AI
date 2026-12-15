import { Activity } from 'lucide-react'
import { Link } from 'react-router-dom'
import '../../pages/Login.css'

function AuthPageFrame({ children }) {
  return (
    <main className="login-shell">
      <div className="login-atmosphere" aria-hidden="true">
        <div className="login-glow login-glow--blue" />
        <div className="login-glow login-glow--cyan" />
        <div className="login-particle login-particle--one" />
        <div className="login-particle login-particle--two" />
        <div className="login-particle login-particle--three" />
      </div>
      <div className="login-layout login-layout--compact">
        <Link className="login-brand auth-page-brand" to="/login">
          <span className="login-brand-mark">
            <Activity size={21} strokeWidth={2.2} aria-hidden="true" />
          </span>
          <span className="login-brand-name">
            StockSense <strong>AI</strong>
          </span>
        </Link>
        <section className="login-panel">{children}</section>
      </div>
    </main>
  )
}

export default AuthPageFrame

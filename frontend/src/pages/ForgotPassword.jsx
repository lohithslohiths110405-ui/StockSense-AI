import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Mail, ShieldCheck } from 'lucide-react'
import AuthPageFrame from '../components/auth/AuthPageFrame'
import { requestPasswordReset } from '../services/authService'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [submitted, setSubmitted] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setSubmitted(false)
    try {
      await requestPasswordReset(email)
      setSubmitted(true)
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to process your request. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPageFrame>
      <form className={`login-card${error ? ' login-card--error' : ''}`} onSubmit={submit}>
        <div className="login-card-heading">
          <div className="login-card-mark"><Mail size={19} aria-hidden="true" /></div>
          <p className="login-card-kicker">ACCOUNT RECOVERY</p>
          <h1 className="auth-page-title">Forgot your password?</h1>
          <p className="login-card-description">
            Enter your account email. If it matches an account, we’ll send a reset link.
          </p>
        </div>
        <div className="login-fields">
          <div className="login-field">
            <label htmlFor="reset-request-email">Email address</label>
            <div className="login-input-wrap">
              <Mail className="login-input-icon" size={17} aria-hidden="true" />
              <input
                id="reset-request-email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                required
                disabled={loading}
              />
            </div>
          </div>
        </div>
        {error && <p className="login-alert" role="alert">{error}</p>}
        {submitted && (
          <p className="login-success-message" role="status">
            <ShieldCheck size={17} aria-hidden="true" />
            If an account exists for that email, password reset instructions will be sent.
          </p>
        )}
        <div className="login-actions">
          <button className="login-submit" type="submit" disabled={loading}>
            <span>{loading ? 'Sending request…' : 'Send reset link'}</span>
            {loading ? <span className="login-spinner" aria-hidden="true" /> : <ArrowRight size={18} aria-hidden="true" />}
          </button>
          <p className="login-register-prompt">
            <Link to="/login"><ArrowLeft size={14} aria-hidden="true" /> Back to sign in</Link>
          </p>
        </div>
        <div className="login-card-footer">
          <ShieldCheck size={15} aria-hidden="true" />
          <span>Reset links expire and can only be used once</span>
        </div>
      </form>
    </AuthPageFrame>
  )
}

export default ForgotPassword

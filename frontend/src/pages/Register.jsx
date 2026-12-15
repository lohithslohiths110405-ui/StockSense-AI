import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeOff, LockKeyhole, Mail, Phone, ShieldCheck, UserRound } from 'lucide-react'
import AuthPageFrame from '../components/auth/AuthPageFrame'
import { useAuth } from '../context/AuthContext'

function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [passwordVisible, setPasswordVisible] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    const form = event.currentTarget
    try {
      await register({
        full_name: form.elements.full_name.value,
        email: form.elements.email.value,
        mobile_number: form.elements.mobile_number.value || null,
        password: form.elements.password.value,
      })
      navigate('/dashboard', { replace: true })
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to create account.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPageFrame>
      <form className={`login-card${error ? ' login-card--error' : ''}`} onSubmit={submit}>
        <div className="login-card-heading">
          <div className="login-card-mark"><UserRound size={19} aria-hidden="true" /></div>
          <p className="login-card-kicker">STOCKSENSE AI</p>
          <h1 className="auth-page-title">Create your workspace</h1>
          <p className="login-card-description">Set up secure access to your market dashboard.</p>
        </div>
        <div className="login-fields">
          <div className="login-field">
            <label htmlFor="register-name">Full name</label>
            <div className="login-input-wrap">
              <UserRound className="login-input-icon" size={17} aria-hidden="true" />
              <input id="register-name" name="full_name" autoComplete="name" required maxLength={200} placeholder="Your full name" disabled={loading} />
            </div>
          </div>
          <div className="login-field">
            <label htmlFor="register-email">Email address</label>
            <div className="login-input-wrap">
              <Mail className="login-input-icon" size={17} aria-hidden="true" />
              <input id="register-email" name="email" type="email" autoComplete="email" required placeholder="you@example.com" disabled={loading} />
            </div>
          </div>
          <div className="login-field">
            <label htmlFor="register-mobile">Mobile number <span className="font-normal text-slate-500">(optional)</span></label>
            <div className="login-input-wrap">
              <Phone className="login-input-icon" size={17} aria-hidden="true" />
              <input id="register-mobile" name="mobile_number" type="tel" autoComplete="tel" placeholder="Add a number for mobile login" disabled={loading} />
            </div>
          </div>
          <div className="login-field">
            <label htmlFor="register-password">Password</label>
            <div className="login-input-wrap">
              <LockKeyhole className="login-input-icon" size={17} aria-hidden="true" />
              <input id="register-password" name="password" type={passwordVisible ? 'text' : 'password'} autoComplete="new-password" required minLength={8} maxLength={128} placeholder="8+ characters, upper/lowercase and digit" disabled={loading} />
              <button className="login-password-toggle" type="button" onClick={() => setPasswordVisible((visible) => !visible)} aria-label={passwordVisible ? 'Hide password' : 'Show password'} aria-pressed={passwordVisible} disabled={loading}>
                {passwordVisible ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
              </button>
            </div>
          </div>
        </div>
        {error && <p className="login-alert" role="alert">{error}</p>}
        <div className="login-actions">
          <button className="login-submit" type="submit" disabled={loading}>
            <span>{loading ? 'Creating account…' : 'Create account'}</span>
            {loading ? <span className="login-spinner" aria-hidden="true" /> : <ArrowRight size={18} aria-hidden="true" />}
          </button>
          <p className="login-register-prompt">
            Already registered? <Link to="/login">Sign in</Link>
          </p>
        </div>
        <div className="login-card-footer">
          <ShieldCheck size={15} aria-hidden="true" />
          <span>Your password is protected with secure hashing</span>
        </div>
      </form>
    </AuthPageFrame>
  )
}

export default Register

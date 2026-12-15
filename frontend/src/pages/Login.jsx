import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Activity, ArrowRight, Eye, EyeOff, LockKeyhole, Mail, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import './Login.css'

function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [success, setSuccess] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    const formData = new FormData(event.currentTarget)

    try {
      await login({
        identifier: formData.get('identifier'),
        password: formData.get('password'),
      })
      setSuccess(true)
      window.setTimeout(
        () => navigate(location.state?.from?.pathname || '/dashboard', { replace: true }),
        500,
      )
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to sign in.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-shell">
      <div className="login-atmosphere" aria-hidden="true">
        <div className="login-glow login-glow--blue" />
        <div className="login-glow login-glow--cyan" />
        <div className="login-particle login-particle--one" />
        <div className="login-particle login-particle--two" />
        <div className="login-particle login-particle--three" />
        <svg className="login-chart" viewBox="0 0 1440 620" preserveAspectRatio="none">
          <defs>
            <linearGradient id="login-chart-stroke" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0%" stopColor="#10b981" stopOpacity="0" />
              <stop offset="45%" stopColor="#10b981" stopOpacity="0.38" />
              <stop offset="100%" stopColor="#22d3ee" stopOpacity="0.06" />
            </linearGradient>
          </defs>
          <path className="login-chart-grid" d="M0 150H1440M0 310H1440M0 470H1440" />
          <path
            className="login-chart-line"
            d="M-20 440 L90 410 155 422 230 355 295 378 365 318 430 340 505 263 565 287 650 202 722 238 790 188 855 215 925 155 1005 178 1078 117 1150 142 1225 82 1296 110 1378 53 1460 72"
            fill="none"
            stroke="url(#login-chart-stroke)"
            strokeWidth="2"
            vectorEffect="non-scaling-stroke"
          />
          <path
            className="login-chart-line login-chart-line--soft"
            d="M-20 500 L110 476 190 489 270 436 350 453 435 399 520 420 605 354 690 373 775 315 865 342 950 277 1035 298 1120 237 1205 260 1290 194 1380 217 1460 165"
            fill="none"
            stroke="url(#login-chart-stroke)"
            strokeWidth="1.5"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
      </div>

      <div className="login-layout">
        <section className="login-story" aria-label="StockSense AI overview">
          <div className="login-brand" data-entry="1">
            <span className="login-brand-mark">
              <Activity size={21} strokeWidth={2.2} aria-hidden="true" />
            </span>
            <span className="login-brand-name">
              StockSense <strong>AI</strong>
            </span>
          </div>

          <div className="login-story-copy" data-entry="2">
            <p className="login-eyebrow">
              <span className="login-eyebrow-dot" />
              Your market, in focus
            </p>
            <h1>
              Make sense of
              <br />
              the <span>market moves.</span>
            </h1>
            <p className="login-story-description">
              Bring market context, price forecasts, and the stocks you follow into one
              clear workspace.
            </p>
          </div>

          <div className="login-feature-list" data-entry="3">
            <div className="login-feature">
              <span className="login-feature-icon"><Activity size={16} aria-hidden="true" /></span>
              <span>Market insights</span>
            </div>
            <div className="login-feature">
              <span className="login-feature-icon"><ArrowRight size={16} aria-hidden="true" /></span>
              <span>Next-day forecasts</span>
            </div>
            <div className="login-feature">
              <span className="login-feature-icon"><ShieldCheck size={16} aria-hidden="true" /></span>
              <span>Your watchlists</span>
            </div>
          </div>

          <p className="login-story-footnote" data-entry="4">
            CLARITY FOR EVERY MARKET SESSION
          </p>
        </section>

        <section className="login-panel" aria-labelledby="login-title">
          <form
            className={`login-card${error ? ' login-card--error' : ''}${success ? ' login-card--success' : ''}`}
            onSubmit={submit}
          >
            <div className="login-card-heading" data-entry="1">
              <div className="login-card-mark">
                <Activity size={19} strokeWidth={2.2} aria-hidden="true" />
              </div>
              <p className="login-card-kicker">STOCKSENSE AI</p>
              <h2 id="login-title">Welcome back</h2>
              <p className="login-card-description">Sign in to your market workspace.</p>
            </div>

            <div className="login-fields" data-entry="2">
              <div className="login-field">
                <label htmlFor="login-identifier">Email or mobile number</label>
                <div className="login-input-wrap">
                  <Mail className="login-input-icon" size={17} aria-hidden="true" />
                  <input
                    id="login-identifier"
                    name="identifier"
                    type="text"
                    autoComplete="username"
                    placeholder="you@example.com or mobile number"
                    required
                    disabled={loading || success}
                    aria-invalid={Boolean(error)}
                    aria-describedby={error ? 'login-error' : undefined}
                  />
                </div>
              </div>

              <div className="login-field">
                <div className="login-label-row">
                  <label htmlFor="login-password">Password</label>
                  <Link className="login-forgot-link" to="/forgot-password">
                    Forgot password?
                  </Link>
                </div>
                <div className="login-input-wrap">
                  <LockKeyhole className="login-input-icon" size={17} aria-hidden="true" />
                  <input
                    id="login-password"
                    name="password"
                    type={passwordVisible ? 'text' : 'password'}
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    required
                    disabled={loading || success}
                    aria-invalid={Boolean(error)}
                    aria-describedby={error ? 'login-error' : undefined}
                  />
                  <button
                    className="login-password-toggle"
                    type="button"
                    onClick={() => setPasswordVisible((visible) => !visible)}
                    aria-label={passwordVisible ? 'Hide password' : 'Show password'}
                    aria-pressed={passwordVisible}
                    disabled={loading || success}
                  >
                    {passwordVisible
                      ? <EyeOff size={17} aria-hidden="true" />
                      : <Eye size={17} aria-hidden="true" />}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <p className="login-alert" id="login-error" role="alert" key={error}>
                {error}
              </p>
            )}

            {success && (
              <p className="login-success-message" role="status">
                <ShieldCheck size={17} aria-hidden="true" />
                Signed in. Opening your workspace…
              </p>
            )}

            <div className="login-actions" data-entry="3">
              <button
                className="login-submit"
                type="submit"
                disabled={loading || success}
              >
                <span>
                  {success ? 'Welcome back' : loading ? 'Signing you in…' : 'Sign in'}
                </span>
                {loading
                  ? <span className="login-spinner" aria-hidden="true" />
                  : success
                    ? <ShieldCheck size={18} aria-hidden="true" />
                    : <ArrowRight size={18} aria-hidden="true" />}
              </button>
              <p className="login-register-prompt">
                New to StockSense? <Link to="/register">Create an account</Link>
              </p>
            </div>

            <div className="login-card-footer" data-entry="4">
              <ShieldCheck size={15} aria-hidden="true" />
              <span>Secure access to your investing workspace</span>
            </div>
          </form>
        </section>
      </div>
    </main>
  )
}

export default Login

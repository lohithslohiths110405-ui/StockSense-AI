import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Eye, EyeOff, KeyRound, LockKeyhole, ShieldCheck } from 'lucide-react'
import AuthPageFrame from '../components/auth/AuthPageFrame'
import { resetPassword } from '../services/authService'

function ResetPassword() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token') || ''
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [confirmationVisible, setConfirmationVisible] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (password !== confirmation) {
      setError('The passwords do not match.')
      return
    }
    if (password.length < 8 || !/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/\d/.test(password)) {
      setError('Use at least 8 characters, including uppercase, lowercase, and a number.')
      return
    }

    setLoading(true)
    try {
      await resetPassword({ token, new_password: password })
      setSuccess(true)
      setPassword('')
      setConfirmation('')
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to reset your password. The link may have expired.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthPageFrame>
      <form className={`login-card${error ? ' login-card--error' : ''}`} onSubmit={submit}>
        <div className="login-card-heading">
          <div className="login-card-mark"><KeyRound size={19} aria-hidden="true" /></div>
          <p className="login-card-kicker">SECURE ACCOUNT</p>
          <h1 className="auth-page-title">Set a new password</h1>
          <p className="login-card-description">Choose a strong password for your StockSense account.</p>
        </div>
        {!token && !success && <p className="login-alert" role="alert">This reset link is invalid or incomplete.</p>}
        {!success && (
          <>
            <div className="login-fields">
              <div className="login-field">
                <label htmlFor="new-password">New password</label>
                <div className="login-input-wrap">
                  <LockKeyhole className="login-input-icon" size={17} aria-hidden="true" />
                  <input
                    id="new-password"
                    type={passwordVisible ? 'text' : 'password'}
                    autoComplete="new-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    required
                    minLength={8}
                    maxLength={128}
                    disabled={loading || !token}
                  />
                  <button className="login-password-toggle" type="button" onClick={() => setPasswordVisible((visible) => !visible)} aria-label={passwordVisible ? 'Hide password' : 'Show password'} aria-pressed={passwordVisible} disabled={loading}>
                    {passwordVisible ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
                  </button>
                </div>
              </div>
              <div className="login-field">
                <label htmlFor="confirm-password">Confirm new password</label>
                <div className="login-input-wrap">
                  <LockKeyhole className="login-input-icon" size={17} aria-hidden="true" />
                  <input
                    id="confirm-password"
                    type={confirmationVisible ? 'text' : 'password'}
                    autoComplete="new-password"
                    value={confirmation}
                    onChange={(event) => setConfirmation(event.target.value)}
                    required
                    minLength={8}
                    maxLength={128}
                    disabled={loading || !token}
                  />
                  <button className="login-password-toggle" type="button" onClick={() => setConfirmationVisible((visible) => !visible)} aria-label={confirmationVisible ? 'Hide confirmation' : 'Show confirmation'} aria-pressed={confirmationVisible} disabled={loading}>
                    {confirmationVisible ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
                  </button>
                </div>
              </div>
            </div>
            {error && <p className="login-alert" role="alert">{error}</p>}
            <div className="login-actions">
              <button className="login-submit" type="submit" disabled={loading || !token}>
                <span>{loading ? 'Updating password…' : 'Update password'}</span>
                {loading ? <span className="login-spinner" aria-hidden="true" /> : <ArrowRight size={18} aria-hidden="true" />}
              </button>
            </div>
          </>
        )}
        {success && (
          <>
            <p className="login-success-message" role="status">
              <ShieldCheck size={17} aria-hidden="true" />
              Password updated. You can now sign in with your new password.
            </p>
            <p className="login-register-prompt"><Link to="/login">Continue to sign in</Link></p>
          </>
        )}
        {!success && (
          <div className="login-card-footer">
            <ShieldCheck size={15} aria-hidden="true" />
            <span>Use 8+ characters with uppercase, lowercase, and a number</span>
          </div>
        )}
        {!success && <p className="login-register-prompt"><Link to="/login"><ArrowLeft size={14} aria-hidden="true" /> Back to sign in</Link></p>}
      </form>
    </AuthPageFrame>
  )
}

export default ResetPassword

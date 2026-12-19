import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Eye, EyeOff, LockKeyhole, ShieldCheck } from 'lucide-react'
import './ResetPassword.css'

const API_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'

function ResetPassword() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')

  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()

    setMessage('')
    setError('')

    if (!token) {
      setError('Invalid password reset link.')
      return
    }

    // Password strength validation
if (password.length < 12) {
  setError('Password must contain at least 12 characters.')
  return
}

if (!/[A-Z]/.test(password)) {
  setError('Password must contain at least one uppercase letter.')
  return
}

if (!/[a-z]/.test(password)) {
  setError('Password must contain at least one lowercase letter.')
  return
}

if (!/[0-9]/.test(password)) {
  setError('Password must contain at least one number.')
  return
}

if (!/[^A-Za-z0-9]/.test(password)) {
  setError('Password must contain at least one special character.')
  return
}

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/auth/reset-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          token,
          new_password: password,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.message || 'Unable to reset password.')
      }

      setMessage(data.message || 'Password reset successfully.')
      setPassword('')
      setConfirmPassword('')
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="reset-page">
      <div className="reset-card">

        {/* Header */}
        <div className="reset-header">
          <div className="reset-logo">
            <LockKeyhole size={30} />
          </div>

          <h1>Reset Password</h1>

          <p>
            Create a new password to securely access your inventory
            management account.
          </p>
        </div>

        {/* Success Message */}
        {message && (
          <div className="reset-success">
            <div className="reset-success-icon">
              <ShieldCheck size={32} />
            </div>

            <h3>Password Updated!</h3>

            <p>{message}</p>

            <Link to="/login" className="reset-submit-btn">
              Go to Sign In
            </Link>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="reset-error">
            {error}
          </div>
        )}

        {/* Reset Form */}
        {!message && (
          <>
            <form onSubmit={handleSubmit} className="reset-form">

              {/* New Password */}
              <div className="reset-form-group">
                <label htmlFor="new-password">
                  New Password
                </label>

                <div className="reset-input-wrapper">
                  <LockKeyhole size={18} className="reset-input-icon" />

                  <input
                    id="new-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter new password"
                    minLength={12}
                    autoComplete="new-password"
                    required
                  />

                  <button
                    type="button"
                    className="reset-eye-btn"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? (
                      <EyeOff size={19} />
                    ) : (
                      <Eye size={19} />
                    )}
                  </button>
                </div>

                <small>
                    Use at least 12 characters, including uppercase, lowercase,
                    a number and a special character.
                </small>
              </div>

              {/* Confirm Password */}
              <div className="reset-form-group">
                <label htmlFor="confirm-password">
                  Confirm New Password
                </label>

                <div className="reset-input-wrapper">
                  <LockKeyhole size={18} className="reset-input-icon" />

                  <input
                    id="confirm-password"
                    type={showConfirmPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Confirm your new password"
                    minLength={12}
                    autoComplete="new-password"
                    required
                  />

                  <button
                    type="button"
                    className="reset-eye-btn"
                    onClick={() =>
                      setShowConfirmPassword(!showConfirmPassword)
                    }
                    aria-label={
                      showConfirmPassword
                        ? 'Hide confirm password'
                        : 'Show confirm password'
                    }
                  >
                    {showConfirmPassword ? (
                      <EyeOff size={19} />
                    ) : (
                      <Eye size={19} />
                    )}
                  </button>
                </div>
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                className="reset-submit-btn"
                disabled={loading || !token}
              >
                {loading ? 'Updating Password...' : 'Reset Password'}
              </button>

            </form>

            {/* Footer */}
            <div className="reset-footer">
              <Link to="/login">
                ← Back to Sign In
              </Link>
            </div>
          </>
        )}

        <div className="reset-security-note">
          <ShieldCheck size={15} />
          <span>Your account security matters to us.</span>
        </div>

      </div>

      <div className="reset-branding">
        Smart Inventory Forecasting System
      </div>
    </div>
  )
}

export default ResetPassword
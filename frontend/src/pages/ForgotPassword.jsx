import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Mail, ShieldCheck, LockKeyhole } from 'lucide-react'
import './ResetPassword.css'

const API_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()

    setMessage('')
    setError('')
    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/auth/forgot-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.message || 'Unable to process request.')
      }

      setMessage(data.message)
      setEmail('')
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
            <Mail size={30} />
          </div>

          <h1>Forgot Password?</h1>

          <p>
            Don't worry! Enter your registered email address
            and we'll send you a link to reset your password.
          </p>
        </div>

        {/* Success Message */}
        {message && (
          <div className="reset-success">
            <div className="reset-success-icon">
              <ShieldCheck size={32} />
            </div>

            <h3>Request Submitted!</h3>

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

        {/* Forgot Password Form */}
        {!message && (
          <>
            <form onSubmit={handleSubmit} className="reset-form">

              <div className="reset-form-group">
                <label htmlFor="forgot-email">
                  Email Address
                </label>

                <div className="reset-input-wrapper">
                  <Mail
                    size={18}
                    className="reset-input-icon"
                  />

                  <input
                    id="forgot-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter your registered email"
                    autoComplete="email"
                    required
                  />
                </div>

                <small>
                  We'll send a password reset link if an account exists.
                </small>
              </div>

              <button
                type="submit"
                className="reset-submit-btn"
                disabled={loading}
              >
                {loading ? 'Sending Reset Link...' : 'Send Reset Link'}
              </button>

            </form>

            <div className="reset-footer">
              <Link to="/login">
                ← Back to Sign In
              </Link>
            </div>
          </>
        )}

        {/* Security Note */}
        <div className="reset-security-note">
          <LockKeyhole size={15} />
          <span>Your account security matters to us.</span>
        </div>

      </div>

      <div className="reset-branding">
        Smart Inventory Forecasting System
      </div>
    </div>
  )
}

export default ForgotPassword
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Package,
  Eye,
  EyeOff,
  TrendingUp,
  ShieldCheck,
  BarChart3,
} from 'lucide-react'
import { useAuth } from '../context/useAuth'
import './Register.css'

function Register() {
  const navigate = useNavigate()
  const { register } = useAuth()

  const [formData, setFormData] = useState({
    business_name: '',
    business_type: '',
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
  })

  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match.')
      return
    }

    // Password strength validation
const password = formData.password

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

    setLoading(true)

    try {
      const registrationData = { ...formData }
delete registrationData.confirm_password

      await register(registrationData)

      alert('Account created successfully! Please sign in.')
      navigate('/login')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="register-page">

      {/* Left Branding Section */}
      <section className="register-brand">

        <Link to="/login" className="register-logo">
          <div className="register-logo-icon">
            <Package size={27} />
          </div>
          <span>SmartInventory</span>
        </Link>

        <div className="register-brand-content">
          <div className="register-badge">
            <span className="register-badge-dot"></span>
            SMART INVENTORY MANAGEMENT
          </div>

          <h1>
            Manage your inventory.
            <span> Grow your business.</span>
          </h1>

          <p>
            Make smarter inventory decisions with AI-powered demand
            forecasting, intelligent reorder recommendations and
            real-time inventory insights.
          </p>

          <div className="register-features">

            <div className="register-feature">
              <div className="register-feature-icon">
                <TrendingUp size={21} />
              </div>

              <div>
                <h3>AI Demand Forecasting</h3>
                <p>Predict future product demand.</p>
              </div>
            </div>

            <div className="register-feature">
              <div className="register-feature-icon">
                <Package size={21} />
              </div>

              <div>
                <h3>Smart Reorder Recommendations</h3>
                <p>Know when and how much to reorder.</p>
              </div>
            </div>

            <div className="register-feature">
              <div className="register-feature-icon">
                <BarChart3 size={21} />
              </div>

              <div>
                <h3>Business Insights</h3>
                <p>Understand sales and stock performance.</p>
              </div>
            </div>

          </div>
        </div>

        <div className="register-brand-footer">
          <ShieldCheck size={17} />
          <span>Smart decisions. Better inventory control.</span>
        </div>

      </section>

      {/* Right Registration Section */}
      <section className="register-form-section">

        <div className="register-form-container">

          <div className="register-heading">
            <span className="register-step">GET STARTED</span>

            <h2>Create your account</h2>

            <p>
              Set up your business account to get started.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="register-form">

            <div className="register-form-grid">

              {/* Business Name */}
              <div className="register-field">
                <label htmlFor="business_name">
                  Business Name
                </label>

                <input
                  id="business_name"
                  type="text"
                  name="business_name"
                  placeholder="Enter business name"
                  value={formData.business_name}
                  onChange={handleChange}
                  required
                />
              </div>

              {/* Business Type */}
              <div className="register-field">
                <label htmlFor="business_type">
                  Business Type
                </label>

                <select
                  id="business_type"
                  name="business_type"
                  value={formData.business_type}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select business type</option>
                  <option value="Retail">Retail</option>
                  <option value="Grocery">Grocery</option>
                  <option value="Electronics">Electronics</option>
                  <option value="Wholesale">Wholesale</option>
                  <option value="Other">Other</option>
                </select>
              </div>

              {/* Full Name */}
              <div className="register-field">
                <label htmlFor="full_name">
                  Full Name
                </label>

                <input
                  id="full_name"
                  type="text"
                  name="full_name"
                  placeholder="Enter your full name"
                  value={formData.full_name}
                  onChange={handleChange}
                  required
                />
              </div>

              {/* Email */}
              <div className="register-field">
                <label htmlFor="email">
                  Email Address
                </label>

                <input
                  id="email"
                  type="email"
                  name="email"
                  placeholder="Enter your email"
                  value={formData.email}
                  onChange={handleChange}
                  required
                />
              </div>

              {/* Password */}
              <div className="register-field">
                <label htmlFor="password">
                  Password
                </label>

                <div className="register-password-wrapper">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    placeholder="Create a password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    minLength={12}
                  />

                  <button
                    type="button"
                    className="register-password-toggle"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={
                      showPassword ? 'Hide password' : 'Show password'
                    }
                  >
                    {showPassword ? (
                      <EyeOff size={19} />
                    ) : (
                      <Eye size={19} />
                    )}
                  </button>
                </div>
              </div>

              {/* Confirm Password */}
              <div className="register-field">
                <label htmlFor="confirm_password">
                  Confirm Password
                </label>

                <div className="register-password-wrapper">
                  <input
                    id="confirm_password"
                    type={showConfirmPassword ? 'text' : 'password'}
                    name="confirm_password"
                    placeholder="Confirm your password"
                    value={formData.confirm_password}
                    onChange={handleChange}
                    required
                  />

                  <button
                    type="button"
                    className="register-password-toggle"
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

            </div>

            {error && (
              <div className="register-error">
                {error}
              </div>
            )}

            <button
              type="submit"
              className="register-submit"
              disabled={loading}
            >
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>

          </form>

          <div className="register-login-link">
            Already have an account?
            <Link to="/login"> Sign in</Link>
          </div>

          <div className="register-security">
            <ShieldCheck size={16} />
            Your account information is securely protected.
          </div>

        </div>

      </section>

    </div>
  )
}

export default Register
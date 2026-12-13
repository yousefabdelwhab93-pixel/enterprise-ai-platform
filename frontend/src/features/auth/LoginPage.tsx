
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from './AuthContext'
import type { LoginRequest } from './auth.types'
import './LoginPage.css'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()

  const [form, setForm] = useState<LoginRequest>({
    tenant_id: '',
    email: '',
    password: '',
  })

  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)

    try {
      await login(form)
      navigate('/dashboard', { replace: true })
    } catch {
      setError('Login failed. Please check your credentials and try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-brand">
        <div className="brand-content">
          <div className="brand-logo">N</div>

          <h1>NEXORA</h1>
          <p className="brand-subtitle">
            Knowledge & Intelligence Platform
          </p>

          <div className="brand-description">
            <h2>Turn knowledge into intelligence.</h2>
            <p>
              Unify your organizational knowledge with intelligent AI-powered
              search, retrieval, and support.
            </p>
          </div>

          <p className="brand-footer">
            Intelligent knowledge. Better decisions.
          </p>
        </div>
      </section>

      <section className="login-form-section">
        <div className="login-card">
          <div className="login-heading">
            <span className="welcome-label">WELCOME BACK</span>
            <h2>Sign in to your account</h2>
            <p>Enter your workspace credentials to continue.</p>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="form-field">
              <label htmlFor="tenant_id">Tenant ID</label>
              <input
                id="tenant_id"
                type="text"
                placeholder="Enter your tenant ID"
                value={form.tenant_id}
                onChange={(event) =>
                  setForm({ ...form, tenant_id: event.target.value })
                }
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                type="email"
                placeholder="name@company.com"
                value={form.email}
                onChange={(event) =>
                  setForm({ ...form, email: event.target.value })
                }
                required
              />
            </div>

            <div className="form-field">
              <div className="password-label">
                <label htmlFor="password">Password</label>
              </div>

              <div className="password-input">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Enter your password"
                  value={form.password}
                  onChange={(event) =>
                    setForm({ ...form, password: event.target.value })
                  }
                  required
                />

                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
            </div>

            {error && (
              <div className="login-error" role="alert">
                {error}
              </div>
            )}

            <button
              className="login-button"
              type="submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <p className="login-security">
            Secure enterprise authentication
          </p>
        </div>

        <footer className="login-copyright">
          © {new Date().getFullYear()} NEXORA. All rights reserved.
        </footer>
      </section>
    </main>
  )
}

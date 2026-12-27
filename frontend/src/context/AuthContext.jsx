import { useEffect, useState } from 'react'
import { AuthContext } from './auth-context'
import { authAPI } from '../services/api'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)

  const [loading, setLoading] = useState(
    () => Boolean(localStorage.getItem('access_token'))
  )

  useEffect(() => {
    const handleSessionExpired = () => {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      setUser(null)
      setLoading(false)
    }

    window.addEventListener('auth:session-expired', handleSessionExpired)

    const token = localStorage.getItem('access_token')

    if (!token) {
      return () => {
        window.removeEventListener(
          'auth:session-expired',
          handleSessionExpired
        )
      }
    }

    authAPI
      .getProfile()
      .then((data) => {
        setUser(data.user)
      })
      .catch(() => {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        setUser(null)
      })
      .finally(() => {
        setLoading(false)
      })

    return () => {
      window.removeEventListener(
        'auth:session-expired',
        handleSessionExpired
      )
    }
  }, [])

  const login = async (credentials) => {
    const data = await authAPI.login(credentials)

    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)

    try {
      const profile = await authAPI.getProfile()
      setUser(profile.user)
      return data
    } catch (error) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      setUser(null)
      throw error
    }
  }

  const register = async (userData) => {
    return await authAPI.register(userData)
  }

  const logout = async () => {
    const accessToken = localStorage.getItem('access_token')
    const refreshToken = localStorage.getItem('refresh_token')

    try {
      if (accessToken && refreshToken) {
        await authAPI.logout(accessToken, refreshToken)
      }
    } catch (error) {
      console.error('Server logout failed:', error)
    } finally {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      setUser(null)
    }
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}
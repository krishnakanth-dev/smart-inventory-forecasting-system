import { useEffect, useState } from 'react'
import { AuthContext } from './auth-context'
import { authAPI } from '../services/api'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)

  const [loading, setLoading] = useState(
    () => Boolean(localStorage.getItem('access_token'))
  )

  useEffect(() => {
    const token = localStorage.getItem('access_token')

    if (!token) return

    authAPI
      .getProfile()
      .then((data) => {
        setUser(data.user)
      })
      .catch(() => {
        localStorage.removeItem('access_token')
        setUser(null)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [])

    const login = async (credentials) => {
    const data = await authAPI.login(credentials)

    localStorage.setItem('access_token', data.access_token)

    try {
      const profile = await authAPI.getProfile()
      setUser(profile.user)
      return data
    } catch (error) {
      localStorage.removeItem('access_token')
      setUser(null)
      throw error
    }
  }
  const register = async (userData) => {
    return await authAPI.register(userData)
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    setUser(null)
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}
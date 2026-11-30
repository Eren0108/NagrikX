import { createContext, createElement, useContext, useState } from 'react'
import api, { TOKEN_KEY, USER_KEY, getApiError } from './api'

function readStoredUser() {
  try {
    const token = localStorage.getItem(TOKEN_KEY)
    const rawUser = localStorage.getItem(USER_KEY)
    if (!token || !rawUser) return null
    return JSON.parse(rawUser)
  } catch {
    return null
  }
}

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(readStoredUser)

  function saveSession(token, userObj) {
    localStorage.setItem(TOKEN_KEY, token)
    localStorage.setItem(USER_KEY, JSON.stringify(userObj))
    setUser(userObj)
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    setUser(null)
  }

  async function login(email, password) {
    try {
      const normalizedEmail = String(email || '').trim().toLowerCase()
      const { data } = await api.post('/login', {
        email: normalizedEmail,
        password,
      })
      const nextUser = {
        email: normalizedEmail,
        name: data.name,
        role: data.role,
      }
      saveSession(data.token, nextUser)
      return { ok: true, user: nextUser }
    } catch (err) {
      return { ok: false, error: getApiError(err, 'Invalid email or password.') }
    }
  }

  async function register(name, email, password) {
    try {
      const cleanName = String(name || '').trim()
      const normalizedEmail = String(email || '').trim().toLowerCase()
      await api.post('/register', {
        name: cleanName,
        email: normalizedEmail,
        password,
      })
      return await login(normalizedEmail, password)
    } catch (err) {
      return { ok: false, error: getApiError(err, 'Registration failed.') }
    }
  }

  function logout() {
    clearSession()
  }

  return createElement(
    AuthContext.Provider,
    { value: { user, login, register, logout } },
    children,
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}

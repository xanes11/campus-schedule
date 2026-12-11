import { createContext, useContext, useEffect, useState } from 'react'
import { api, handleSessionExpiry } from './api'

const SessionContext = createContext(null)

export function SessionProvider({ children }) {
  const [session, setSession] = useState({ user: null, checking: true, error: '' })
  const [attempt, setAttempt] = useState(0)

  function signOut() {
    localStorage.removeItem('campus-token')
    setSession({ user: null, checking: false, error: '' })
  }

  useEffect(() => handleSessionExpiry(signOut), [])
  useEffect(() => {
    if (!localStorage.getItem('campus-token')) {
      setSession({ user: null, checking: false, error: '' })
      return
    }
    const controller = new AbortController()
    api('/auth/me', { signal: controller.signal })
      .then(user => setSession({ user, checking: false, error: '' }))
      .catch(error => {
        if (error.name !== 'AbortError' && error.status !== 401) {
          setSession({ user: null, checking: false, error: error.message })
        }
      })
    return () => controller.abort()
  }, [attempt])

  async function signIn(email, password) {
    const data = await api('/auth/login', {
      method: 'POST',
      body: new URLSearchParams({ username: email, password }),
      publicRequest: true,
    })
    localStorage.setItem('campus-token', data.access_token)
    try {
      const user = await api('/auth/me')
      setSession({ user, checking: false, error: '' })
    } catch (error) {
      signOut()
      throw error
    }
  }

  function retry() {
    setSession({ user: null, checking: true, error: '' })
    setAttempt(value => value + 1)
  }

  return (
    <SessionContext.Provider value={{ ...session, signIn, signOut, retry }}>
      {children}
    </SessionContext.Provider>
  )
}

export function useSession() {
  return useContext(SessionContext)
}

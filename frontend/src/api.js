const origin = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
export const docsUrl = origin + '/docs'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

let onSessionExpired = null

export function handleSessionExpiry(handler) {
  onSessionExpired = handler
  return () => { onSessionExpired = null }
}

export async function api(path, { method = 'GET', body, signal, publicRequest = false } = {}) {
  const headers = {}
  const token = publicRequest ? null : localStorage.getItem('campus-token')
  if (token) headers.Authorization = 'Bearer ' + token
  if (body && !(body instanceof URLSearchParams)) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(origin + '/api' + path, { method, headers, body, signal })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError('Нет связи с сервером. Проверьте, запущен ли backend.', 0)
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && token && token === localStorage.getItem('campus-token')) {
      onSessionExpired?.()
    }
    throw new ApiError(data?.detail || 'Сервер вернул ошибку. Попробуйте ещё раз.', response.status)
  }
  return data
}

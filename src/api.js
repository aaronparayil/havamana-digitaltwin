import { API_BASE } from './hooks/useApiHealth'

/**
 * Calls the API and returns its JSON answer, or null if there is nothing to return.
 * Throws an Error whose message can be shown to the user; `status` is the HTTP code.
 */
export async function requestJson(path, { method = 'GET', body, signal } = {}) {
  let res
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: body && { 'Content-Type': 'application/json' },
      body: body && JSON.stringify(body),
      signal,
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err
    if (err.name === 'TimeoutError') throw new Error('The backend took too long to answer. Please try again.')
    throw new Error('The website is not reachable. Check that it is still running, then try again.')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) {
    const error = new Error(data?.error ?? `The API returned an error (${res.status}).`)
    error.status = res.status
    throw error
  }
  return data
}

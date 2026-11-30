// Petit client fetch : session (cookie HttpOnly) + en-tête CSRF.
let csrfToken = null

async function ensureCsrf(force = false) {
  if (csrfToken && !force) return csrfToken
  const r = await fetch('/api/csrf/', { credentials: 'same-origin' })
  csrfToken = (await r.json()).csrfToken
  return csrfToken
}

export async function api(path, { method = 'GET', body } = {}) {
  const headers = { Accept: 'application/json' }
  if (method !== 'GET') {
    headers['X-CSRFToken'] = await ensureCsrf()
    headers['Content-Type'] = 'application/json'
  }
  let res = await fetch('/api' + path, {
    method, headers, credentials: 'same-origin',
    body: body ? JSON.stringify(body) : undefined,
  })
  if (res.status === 403 && method !== 'GET') {
    // jeton CSRF périmé (ex. après login/logout) : on le renouvelle une fois
    headers['X-CSRFToken'] = await ensureCsrf(true)
    res = await fetch('/api' + path, {
      method, headers, credentials: 'same-origin',
      body: body ? JSON.stringify(body) : undefined,
    })
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    const err = new Error(extractError(data) || `Erreur ${res.status}`)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

function extractError(d) {
  if (!d) return ''
  if (d.detail) return d.detail
  return Object.entries(d).map(([k, v]) => `${k}: ${[].concat(v).join(' ')}`).join(' · ')
}

export const resetCsrf = () => { csrfToken = null }

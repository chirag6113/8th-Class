export class ApiError extends Error {
  constructor(status, body) {
    super(body?.error || 'network')
    this.status = status
    this.kind = body?.error || 'network'   // general problem
    this.field = body?.field               // which input, when the form is invalid
    this.code = body?.code                 // why it is invalid
  }
}

async function call(method, path, data) {
  const isForm = data instanceof FormData
  let res
  try {
    res = await fetch('/api' + path, {
      method,
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'SmartHealth', ...(data && !isForm ? { 'Content-Type': 'application/json' } : {}) },
      body: data ? (isForm ? data : JSON.stringify(data)) : undefined,
    })
  } catch {
    throw new ApiError(0, { error: 'network' })
  }
  const body = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, body || { error: 'server_error' })
  return body
}

export const api = {
  get: (p) => call('GET', p),
  post: (p, d = {}) => call('POST', p, d),
  put: (p, d) => call('PUT', p, d),
  del: (p, d) => call('DELETE', p, d),
}

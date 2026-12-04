import type { PlanResponse, TripInput } from './types'

// Empty in development, where Vite proxies /api to the local backend.
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

export async function planTrip(input: TripInput): Promise<PlanResponse> {
  let res: Response
  try {
    res = await fetch(`${API_URL}/api/plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    })
  } catch {
    throw new Error('Could not reach the route planning server. Check your connection and try again.')
  }
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(errorMessage(body) ?? `Request failed (${res.status})`)
  return body as PlanResponse
}

function errorMessage(body: unknown): string | undefined {
  if (!body || typeof body !== 'object') return undefined
  const entries = Object.entries(body as Record<string, unknown>)
  if (!entries.length) return undefined
  return entries
    .map(([field, msg]) => (field === 'detail' ? String(msg) : `${field}: ${[msg].flat().join(' ')}`))
    .join('\n')
}

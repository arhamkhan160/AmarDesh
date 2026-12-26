// Live mode: the app talks to the AmarDesh gateway and signs in with Supabase Auth.
// It switches on only when all three VITE_* values are set at build time; without
// them (local dev, the Playwright suite) the app keeps running on the sample data.
import { createClient } from '@supabase/supabase-js'
import { CATEGORIES } from './data.js'

const env = import.meta.env
const API = env.VITE_API_URL?.replace(/\/$/, '')
export const LIVE = Boolean(API && env.VITE_SUPABASE_URL && env.VITE_SUPABASE_ANON_KEY)
export const supabase = LIVE ? createClient(env.VITE_SUPABASE_URL, env.VITE_SUPABASE_ANON_KEY) : null

// FastAPI errors: {detail: "..."}, {detail: {errors: [...]}} or {detail: [{msg}]}.
const reason = (j) => {
  const d = j?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((e) => e.msg).join('; ')
  if (d?.errors) return d.errors.join('; ')
}

async function call(path, { method = 'GET', body, form, anon } = {}) {
  const headers = {}
  if (!anon) {
    const { data } = await supabase.auth.getSession()
    headers.Authorization = `Bearer ${data.session?.access_token ?? ''}`
  }
  if (body) headers['Content-Type'] = 'application/json'
  let r
  try {
    r = await fetch(API + path, { method, headers, body: form ?? (body && JSON.stringify(body)) })
  } catch {
    throw Object.assign(new Error('Could not reach AmarDesh. The server may be waking up; try again in a minute.'), { retry: true })
  }
  const text = await r.text()
  let json = null
  try { json = text ? JSON.parse(text) : null } catch { /* an HTML error page from the host */ }
  // 502/503/504 come from Render while a sleeping service starts: worth retrying.
  if (!r.ok) throw Object.assign(new Error(reason(json) || `Request failed (${r.status})`), { retry: r.status >= 502 })
  return json
}

// The backend's ten statuses, shown as the app's four; the rest are pending.
const SHOW = { in_progress: 'in_progress', resolved: 'resolved', rejected: 'rejected' }
const severity = (s) => (s == null ? null : s * 10)
// What a ward office can do from each backend status (issue_lifecycle.py). 'approve'/'reject'
// on pending_review go through the review queue, the only way out of that status.
const NEXT = {
  pending_review: [['approve', 'Verify', 'Checked and confirmed.'], ['reject', 'Reject', 'Not a public issue.']],
  verified: [['assigned', 'Take it on', 'Assigned to this office.']],
  assigned: [['in_progress', 'Start work', 'Crew assigned to the spot.']],
  reopened: [['in_progress', 'Start work', 'Back on it.']],
  in_progress: [['resolved', 'Mark resolved', 'Fixed and checked on site.']],
  resolved: [['reopened', 'Reopen', 'Reopened for another visit.']],
}
const LABEL = {
  submitted: 'Report sent', ai_processing: 'Being checked', pending_review: 'Waiting for the ward office to verify',
  verified: 'Verified', assigned: 'Ward office took it on', in_progress: 'Work started', resolved: 'Resolved',
  reopened: 'Reopened', rejected: 'Rejected', duplicate: 'Joined an earlier report of the same spot',
}

let cats = []
let wardList = []
// Category fields per slug, for the report form.
export const categoryForms = () => cats
export const wardsList = () => wardList

const PAGE = 500
async function allIssues() {
  const all = []
  for (;;) {
    const page = await call(`/issues?limit=${PAGE}&offset=${all.length}`)
    all.push(...page)
    // ponytail: loads every case up front; past a few thousand, filter and page on the server.
    if (page.length < PAGE || all.length >= 5000) return all
  }
}

// Every step of a case with the office's note, oldest first.
export async function loadHistory(issue) {
  const rows = await call(`/issues/${issue.id}/history`)
  const steps = rows.filter((r) => !['submitted', 'ai_processing'].includes(r.to_status))
  if (!steps.length) return issue.updates // cases loaded straight into the database have no history
  return [issue.updates[0], ...steps.map((r) => ({
    at: r.created_at, by: r.note && issue.ward ? `${issue.ward} office` : 'AmarDesh',
    text: r.note ? `${LABEL[r.to_status]}. ${r.note}` : LABEL[r.to_status],
  }))]
}

// Everything the app needs after sign-in: who you are and the issues you can see.
export async function loadAll() {
  const [me, categories, wards, raw] = await Promise.all([call('/me'), call('/categories'), call('/jurisdictions?all=true'), allIssues()])
  cats = categories
  wardList = wards
  // ponytail: CATEGORIES is shared module state the views read; swap its contents for the API's.
  for (const k of Object.keys(CATEGORIES)) delete CATEGORIES[k]
  for (const c of categories) CATEGORIES[c.slug] = c.name
  const catById = Object.fromEntries(categories.map((c) => [c.id, c]))
  const wardById = Object.fromEntries(wards.map((w) => [w.id, w.name]))
  const rawById = Object.fromEntries(raw.map((r) => [r.id, r]))
  // A duplicate is already counted in the case it joined. Only its own reporter still sees it, at that case's status.
  const issues = raw.filter((r) => r.status !== 'duplicate' || r.reporter_id === me.id).map((r) => {
    const sd = r.structured_data || {}
    const cat = catById[r.category_id]
    const ward = wardById[r.jurisdiction_id]
    const status = SHOW[(rawById[r.duplicate_of_issue_id] ?? r).status] ?? 'pending'
    const updates = [{ at: r.created_at, by: 'Reporter', text: 'Report sent with 1 photo.' }]
    if (r.status !== 'submitted') updates.push({ at: r.updated_at, by: ward ? `${ward} office` : 'AmarDesh', text: LABEL[r.status], status })
    return {
      id: r.id, raw: r.status, own: r.reporter_id === me.id,
      title: sd.title || cat?.name || 'Issue', category: cat?.slug ?? 'other', status,
      description: r.description || '', area: sd.area || r.address || ward || `${r.latitude.toFixed(4)}, ${r.longitude.toFixed(4)}`,
      ward, latitude: r.latitude, longitude: r.longitude, severity_score: severity(r.severity_score),
      reports: r.report_count, created_at: r.created_at, photo: sd.photo_url, thumb: sd.thumb_url, updates, next: NEXT[r.status] ?? [],
    }
  })
  return { me, issues }
}

// The public map: verified issues for anyone, no account needed.
export async function loadPublic() {
  const rows = await call('/issues/public', { anon: true })
  return rows.map((r) => ({
    id: r.id, title: r.title || CATEGORIES[r.category] || r.category.replace(/_/g, ' '), category: r.category, status: SHOW[r.status] ?? 'pending',
    description: r.description || '', area: r.area || r.address || r.ward || '', ward: r.ward,
    latitude: r.latitude, longitude: r.longitude, severity_score: severity(r.severity_score),
    reports: r.report_count, created_at: r.created_at, photo: r.photo_url, thumb: r.thumb_url, updates: [], next: [],
  }))
}

// Upload the photo (imgbb, via issues-service), then send the report.
export async function sendReport({ file, slug, fields, title, area, description, latitude, longitude }) {
  const form = new FormData()
  form.append('file', file)
  const { media_url, thumb_url } = await call('/media/upload', { method: 'POST', form })
  const cat = cats.find((c) => c.slug === slug)
  return call('/issues', {
    method: 'POST',
    // title/area/photo_url ride in structured_data: the backend keeps keys its forms don't define.
    body: { category_id: cat.id, structured_data: { ...fields, title, area, photo_url: media_url, thumb_url }, description, latitude, longitude, media_url },
  })
}

export async function moveIssue(issue, to, note) {
  if (issue.raw === 'pending_review') {
    const queue = await call('/review-queue?status=pending')
    const item = queue.find((q) => q.issue_id === issue.id)
    if (!item) throw new Error('This report is no longer waiting for review.')
    return call(`/review-queue/${item.id}`, { method: 'PATCH', body: { decision: to, note } })
  }
  return call(`/issues/${issue.id}/status`, { method: 'PATCH', body: { status: to, note } })
}

// Admin People page.
export const listUsers = () => call('/users')
export const setUserRole = (id, role, jurisdiction_id) => call(`/users/${id}/role`, { method: 'PATCH', body: { role, jurisdiction_id } })

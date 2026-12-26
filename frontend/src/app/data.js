// ponytail: mock data from the old single-app models. The issues-service now uses different
// statuses and table-driven categories (backend/migrations/002_issues_service.sql); align these
// when SEED is swapped for the issues-service API.

export const CATEGORIES = {
  pothole: 'Pothole',
  garbage: 'Garbage',
  flood: 'Flood',
  broken_light: 'Broken light',
  broken_road: 'Broken road',
  water_leak: 'Water leak',
  fallen_tree: 'Fallen tree',
  fire: 'Fire',
  other: 'Other',
}

export const STATUSES = {
  pending: 'Pending',
  in_progress: 'In progress',
  resolved: 'Resolved',
  rejected: 'Rejected',
}

export const ROLES = { citizen: 'Citizen', authority: 'Ward office', admin: 'Admin' }

// status colours shared by the CSS chips and the map tags
export const STATUS_COLOUR = { pending: '#d42838', in_progress: '#f3b31b', resolved: '#0a7a55', rejected: '#6f6e68' }

// Category glyphs for issues sent without a photo (static markup, no user data).
export const P = {
  road: '<path d="M8 21 11 3M16 21 13 3M12 7v2M12 13v2"/>',
  bin: '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
  drop: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
  bulb: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/>',
  tree: '<path d="M12 21v-6M12 3 6 13h12z"/>',
  fire: '<path d="M12 21a6 6 0 0 0 6-6c0-4-3-6-4-10-1 3-3 4-3 6-1-1-2-2-2-4-2 2-3 5-3 8a6 6 0 0 0 6 6z"/>',
  pin: '<path d="M12 21s7-6.3 7-11.5a7 7 0 0 0-14 0C5 14.7 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
}
export const GLYPH = { pothole: P.road, broken_road: P.road, garbage: P.bin, flood: P.drop, water_leak: P.drop, drainage_waterlogging: P.drop, broken_light: P.bulb, streetlight: P.bulb, fallen_tree: P.tree, fire: P.fire }

const ago = (min) => new Date(Date.now() - min * 60000).toISOString()

export const SEED = [
  { id: '2041', ward: 'Ward 4', photo: '../img/issues/pothole.jpg', thumb: '../img/issues/pothole-thumb.jpg', title: 'Pothole by the bus stop', area: 'Mirpur 10', category: 'pothole', status: 'in_progress', severity_score: 8.2, latitude: 23.8069, longitude: 90.3687, reports: 3, created_at: ago(4),
    description: 'Deep pothole in the left lane by the bus stop. Two rickshaws tipped over this morning.',
    updates: [{ at: ago(4), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(2), by: 'Ward 4 office', text: 'Two more people reported the same spot. A road crew is booked for Thursday morning.', status: 'in_progress' }] },
  { id: '2040', ward: 'Ward 15', title: 'Rubbish pile on the corner', area: 'Dhanmondi', category: 'garbage', status: 'pending', severity_score: 5.1, latitude: 23.7461, longitude: 90.3742, reports: 1, created_at: ago(9),
    description: 'Bins overflowing onto the footpath since Friday.', updates: [{ at: ago(9), by: 'Reporter', text: 'Report sent with 2 photos.' }] },
  { id: '2039', ward: 'Ward 27', title: 'Streetlight out three nights', area: 'Farmgate', category: 'broken_light', status: 'pending', severity_score: 4.4, latitude: 23.7577, longitude: 90.3896, reports: 2, created_at: ago(14),
    description: 'The light outside the pharmacy has been dark for three nights.', updates: [{ at: ago(14), by: 'Reporter', text: 'Report sent with 1 photo.' }] },
  { id: '2038', ward: 'Ward 1', title: 'Water leak under the footpath', area: 'Uttara', category: 'water_leak', status: 'in_progress', severity_score: 6.0, latitude: 23.8759, longitude: 90.3795, reports: 1, created_at: ago(31),
    description: 'Clean water bubbling up between the paving stones.', updates: [{ at: ago(31), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(20), by: 'Water office', text: 'Crew on the way.', status: 'in_progress' }] },
  { id: '2037', ward: 'Ward 9', title: 'Fallen tree across one lane', area: 'Mohammadpur', category: 'fallen_tree', status: 'in_progress', severity_score: 7.3, latitude: 23.7662, longitude: 90.3589, reports: 4, created_at: ago(60),
    description: 'A large branch blocks the left lane after last night’s storm.', updates: [{ at: ago(60), by: 'Reporter', text: 'Report sent with 3 photos.' }, { at: ago(40), by: 'Ward 9 office', text: 'Saw team assigned.', status: 'in_progress' }] },
  { id: '2036', ward: 'Ward 21', photo: '../img/issues/flood.jpg', thumb: '../img/issues/flood-thumb.jpg', title: 'Flooded lane after rain', area: 'Badda', category: 'flood', status: 'resolved', severity_score: 6.8, latitude: 23.7806, longitude: 90.4265, reports: 2, created_at: ago(120),
    description: 'Ankle-deep water, the drain is blocked.', updates: [{ at: ago(120), by: 'Reporter', text: 'Report sent with 2 photos.' }, { at: ago(30), by: 'Ward 21 office', text: 'Drain cleared, water gone.', status: 'resolved' }] },
  { id: '2035', ward: 'Ward 19', title: 'Broken road edge by a school', area: 'Gulshan', category: 'broken_road', status: 'resolved', severity_score: 5.9, latitude: 23.7925, longitude: 90.4078, reports: 1, created_at: ago(180),
    description: 'The road edge has crumbled next to the school gate.', updates: [{ at: ago(180), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(60), by: 'Ward 19 office', text: 'Edge patched.', status: 'resolved' }] },
  { id: '2034', ward: 'Ward 26', photo: '../img/issues/drain.jpg', thumb: '../img/issues/drain-thumb.jpg', title: 'Open drain cover on the footpath', area: 'Tejgaon', category: 'other', status: 'pending', severity_score: 7.9, latitude: 23.7639, longitude: 90.3990, reports: 1, created_at: ago(300),
    description: 'Missing drain cover, easy to step into at night.', updates: [{ at: ago(300), by: 'Reporter', text: 'Report sent with 1 photo.' }] },
  { id: '2033', ward: 'Ward 22', title: 'Smoke from a rubbish fire', area: 'Rampura', category: 'fire', status: 'rejected', severity_score: 3.0, latitude: 23.7610, longitude: 90.4210, reports: 1, created_at: ago(400),
    description: 'Small fire in a pile of rubbish, already out.', updates: [{ at: ago(400), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(380), by: 'Ward 22 office', text: 'Fire was out on arrival; not a public issue.', status: 'rejected' }] },
]

// null: nobody has scored it yet, which is not the same as harmless
export const sevLevel = (s) => (s == null ? 'none' : s >= 7 ? 'high' : s >= 4.5 ? 'medium' : 'low')

export function timeAgo(iso) {
  const m = Math.round((Date.now() - new Date(iso)) / 60000)
  if (m < 1) return 'now'
  if (m < 60) return `${m}m`
  if (m < 60 * 24) return `${Math.round(m / 60)}h`
  return `${Math.round(m / 1440)}d`
}

// "4m ago", but "just now" rather than "now ago".
export const since = (iso) => { const t = timeAgo(iso); return t === 'now' ? 'just now' : `${t} ago` }

// First letters of the first two words. By grapheme, so Bangla vowel signs stay whole and an emoji is skipped, not cut in half.
const graphemes = new Intl.Segmenter()
export const initials = (name) => name.split(/[\s@.]+/).filter((w) => /^[\p{L}\p{N}]/u.test(w)).slice(0, 2)
  .map((w) => [...graphemes.segment(w)][0].segment.toUpperCase()).join('')

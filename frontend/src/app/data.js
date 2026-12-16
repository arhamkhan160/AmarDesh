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

// status colours shared by the CSS chips and the 3D map columns
export const STATUS_COLOUR = { pending: '#c8102e', in_progress: '#f5c518', resolved: '#1f8a4c', rejected: '#8a948f' }

const ago = (min) => new Date(Date.now() - min * 60000).toISOString()

export const SEED = [
  { id: '2041', ward: 'Ward 4', photo: '../img/issues/pothole.jpg', title: 'Pothole by the bus stop', area: 'Mirpur 10', category: 'pothole', status: 'in_progress', severity_score: 8.2, latitude: 23.8069, longitude: 90.3687, reports: 3, created_at: ago(4),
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
  { id: '2036', ward: 'Ward 21', photo: '../img/issues/flood.jpg', title: 'Flooded lane after rain', area: 'Badda', category: 'flood', status: 'resolved', severity_score: 6.8, latitude: 23.7806, longitude: 90.4265, reports: 2, created_at: ago(120),
    description: 'Ankle-deep water, the drain is blocked.', updates: [{ at: ago(120), by: 'Reporter', text: 'Report sent with 2 photos.' }, { at: ago(30), by: 'Ward 21 office', text: 'Drain cleared, water gone.', status: 'resolved' }] },
  { id: '2035', ward: 'Ward 19', title: 'Broken road edge by a school', area: 'Gulshan', category: 'broken_road', status: 'resolved', severity_score: 5.9, latitude: 23.7925, longitude: 90.4078, reports: 1, created_at: ago(180),
    description: 'The road edge has crumbled next to the school gate.', updates: [{ at: ago(180), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(60), by: 'Ward 19 office', text: 'Edge patched.', status: 'resolved' }] },
  { id: '2034', ward: 'Ward 26', photo: '../img/issues/drain.jpg', title: 'Open drain cover on the footpath', area: 'Tejgaon', category: 'other', status: 'pending', severity_score: 7.9, latitude: 23.7639, longitude: 90.3990, reports: 1, created_at: ago(300),
    description: 'Missing drain cover, easy to step into at night.', updates: [{ at: ago(300), by: 'Reporter', text: 'Report sent with 1 photo.' }] },
  { id: '2033', ward: 'Ward 22', title: 'Smoke from a rubbish fire', area: 'Rampura', category: 'fire', status: 'rejected', severity_score: 3.0, latitude: 23.7610, longitude: 90.4210, reports: 1, created_at: ago(400),
    description: 'Small fire in a pile of rubbish, already out.', updates: [{ at: ago(400), by: 'Reporter', text: 'Report sent with 1 photo.' }, { at: ago(380), by: 'Ward 22 office', text: 'Fire was out on arrival; not a public issue.', status: 'rejected' }] },
]

export const sevLevel = (s) => (s >= 7 ? 'high' : s >= 4.5 ? 'medium' : 'low')

export function timeAgo(iso) {
  const m = Math.round((Date.now() - new Date(iso)) / 60000)
  if (m < 1) return 'now'
  if (m < 60) return `${m}m`
  if (m < 60 * 24) return `${Math.round(m / 60)}h`
  return `${Math.round(m / 1440)}d`
}

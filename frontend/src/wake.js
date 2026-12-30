// Render's free services sleep after 15 minutes. Through the gateway they wake one after
// another (about 50 s), so both pages ping them all directly on load, while the visitor is
// still reading the landing page.
// ponytail: each wake spends Render's free monthly hours on all 7; if they run out, wake only gateway and issues.
const SERVICES = ['gateway', 'issues', 'ai-engine', 'business', 'rewards', 'notification', 'analytics']

// Service URLs differ from the gateway's only by name (render.yaml). Any other host: just the API itself.
export const wakeUrls = (api) => [...new Set(SERVICES.map((s) => `${api.replace(/\/$/, '').replace('-gateway.', `-${s}.`)}/healthz`))]

// Render may answer a sleeping service's first pings with an instant 502 that wakes nothing, and
// a no-cors reply hides its status, so every service gets several pings whatever comes back.
export const wake = (api, pings = 6, gap = 4000) => Promise.all(wakeUrls(api).map(async (url) => {
  for (let i = 0; i < pings; i++) {
    if (i) await new Promise((done) => setTimeout(done, gap))
    await fetch(url, { mode: 'no-cors', cache: 'no-store' }).catch(() => {}) // the pages retry their own calls
  }
}))

const API = import.meta.env?.VITE_API_URL
if (API) wake(API)

import { lazy, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { CATEGORIES, STATUSES, ROLES, SEED, GLYPH, P, timeAgo, since, sevLevel, initials } from './data.js'
import { LIVE, supabase, loadAll, sendReport, moveIssue, categoryForms, wardsList, listUsers, setUserRole, loadPublic, loadHistory } from './api.js'

const Map3D = lazy(() => import('./Map3D.jsx'))
const PinMap = lazy(() => import('./PinMap.jsx'))

const Logo = () => <a className="logo" href="../"><img src="../img/logo.png" alt="AmarDesh home" width="360" height="213" /></a>

// Key headings and actions in Bangla and English together.
const H1 = ({ id, bn, en }) => <h1 id={id} className="bi bi--app"><span className="bi__bn" lang="bn">{bn}</span><span className="bi__en">{en}</span></h1>
const Go = ({ href = '#report', current }) => <a className="plate plate--go ad-go" href={href} aria-current={current}><span lang="bn">সমস্যা জানান</span> Report a problem</a>

// The shapla, painted the way alpana is painted on Dhaka's roads at Pohela Boishakh.
const petals = (n, r, w, h, off = 0) => Array.from({ length: n }, (_, k) => <use key={k} href="#ad-petal" x={-w / 2} y={-r} width={w} height={h} transform={`rotate(${off + (360 / n) * k})`} />)
export function Shapla({ className }) {
  return (
    <svg className={className} viewBox="-420 -420 840 840" aria-hidden="true">
      <defs><symbol id="ad-petal" viewBox="-30 -105 60 110"><path d="M0 0C20-28 22-70 0-100C-22-70-20-28 0 0Z" /></symbol></defs>
      <g stroke="var(--rice)" strokeWidth="10" strokeLinejoin="round">
        <g fill="var(--green)">{petals(16, 400, 96, 160)}</g>
        <circle r="262" fill="none" strokeWidth="16" strokeLinecap="round" strokeDasharray="0 31" />
        <g fill="none">{petals(16, 238, 58, 96, 11.25)}</g>
        <g fill="var(--yellow)">{petals(8, 232, 150, 215, 22.5)}</g>
        <g fill="var(--red)">{petals(8, 228, 132, 200)}</g>
        <circle r="62" fill="var(--yellow)" />
        <circle r="30" fill="var(--red)" strokeWidth="8" />
      </g>
    </svg>
  )
}

const TABS = {
  citizen: [['issues', 'Issues'], ['map', 'Map'], ['mine', 'Your reports']],
  authority: [['queue', 'Queue'], ['map', 'Map'], ['issues', 'All issues']],
  admin: [['overview', 'Overview'], ['map', 'Map'], ['issues', 'All issues'], ...(LIVE ? [['people', 'People']] : [])],
}
const HOME = { citizen: 'issues', authority: 'queue', admin: 'overview' }
const OFFICE = { authority: 'Ward office', admin: 'Admin' }

const TITLES = { issues: 'Issues', map: 'Map', mine: 'Your reports', report: 'Report a problem', queue: 'Queue', overview: 'Overview', people: 'People' }
const useTitle = (t) => useEffect(() => { document.title = `${t} · AmarDesh` }, [t])

// The phone layout: one column, one thing at a time.
const phone = () => matchMedia('(max-width: 860px)').matches

// The hash is the router, so the skip link moves focus itself instead of changing it.
const Skip = () => <a className="ad-skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main').focus() }}>Skip to content</a>

// "Mirpur 10 · Ward 4", without saying the ward twice when that is all we know.
const place = (i) => [...new Set([i.area, i.ward])].filter(Boolean).join(' · ')
const bySeverity = (a, b) => (b.severity_score ?? -1) - (a.severity_score ?? -1)

// Animate a state change with the View Transitions API where the browser has it.
const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches
const transition = (fn) => (document.startViewTransition && !reduce() ? document.startViewTransition(() => flushSync(fn)) : fn())
const buzz = () => navigator.vibrate?.(8)

function useStored(key, init) {
  const [v, setV] = useState(() => { try { return JSON.parse(localStorage.getItem(key)) ?? init } catch { return init } })
  const set = (next) => {
    setV(next)
    try { localStorage.setItem(key, JSON.stringify(next)) } catch { /* storage full or blocked: it lasts until the tab closes */ }
  }
  return [v, set]
}

function useHashRoute() {
  const read = () => location.hash.replace(/^#\/?/, '').split('/')
  const [route, setRoute] = useState(read)
  useEffect(() => {
    const on = () => setRoute(read())
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  return route
}

// Read before Supabase clears the link's tokens from the address.
const CAME_TO_RESET = LIVE && location.hash.includes('type=recovery')
const DEAD_LINK = LIVE && location.hash.includes('error_code=')

export default function App() {
  const [rawView, param] = useHashRoute()
  // Sample-data mode: the role is a demo switch and changes live in localStorage.
  const [demoRole, setRole] = useStored('amardesh.role', 'citizen')
  const [mine, setMine] = useStored('amardesh.mine', [])
  const [edits, setEdits] = useStored('amardesh.edits', {})
  const [toast, setToast] = useState(null)
  const demoIssues = useMemo(() => [...mine, ...SEED].map((i) => (edits[i.id] ? { ...i, ...edits[i.id] } : i)), [mine, edits])

  // Live mode: Supabase session, then the signed-in user's role and issues from the API.
  const [session, setSession] = useState(undefined)
  const [recovering, setRecovering] = useState(CAME_TO_RESET)
  const [live, setLive] = useState(null)
  const [loadErr, setLoadErr] = useState(null)
  useEffect(() => {
    if (!LIVE) return
    supabase.auth.getSession().then(({ data }) => setSession(data.session))
    const { data } = supabase.auth.onAuthStateChange((e, s) => { setSession(s); if (e === 'PASSWORD_RECOVERY') setRecovering(true) })
    return () => data.subscription.unsubscribe()
  }, [])
  const reload = () => loadAll().then((d) => { tries.current = 0; setLive(d); setLoadErr(null) }, (e) => setLoadErr(e))
  // A cold start fails with a network error or a 50x: keep retrying for about two minutes.
  const tries = useRef(0)
  const retrying = Boolean(loadErr?.retry) && tries.current < 12
  useEffect(() => {
    if (!retrying) return
    const t = setTimeout(() => { tries.current += 1; reload() }, 8000)
    return () => clearTimeout(t)
  }, [loadErr])
  const userId = session?.user?.id
  useEffect(() => { setLoadErr(null); tries.current = 0; if (LIVE && userId) reload(); else setLive(null) }, [userId])

  // A role the app has no screens for yet (business) gets the citizen app.
  const role = LIVE ? (TABS[live?.me.role] ? live.me.role : 'citizen') : demoRole
  const issues = LIVE ? live?.issues ?? [] : demoIssues

  const allowed = [...TABS[role].map(([id]) => id), 'issues', ...(role === 'citizen' ? ['report', 'mine'] : [])]
  const view = allowed.includes(rawView) ? rawView : HOME[role]

  useTitle(LIVE && !session ? (rawView === 'map' ? 'Public map' : 'Sign in') : TITLES[view])
  useEffect(() => { scrollTo(0, 0) }, [view])

  const say = (text) => setToast({ text, key: Date.now() })
  useEffect(() => { if (!toast) return; const t = setTimeout(() => setToast(null), Math.max(2800, toast.text.length * 60)); return () => clearTimeout(t) }, [toast])

  const addReport = async (issue) => {
    let told = 'Sent to the ward office. You can follow it here.'
    if (LIVE) {
      const sent = await sendReport(issue)
      await reload()
      issue = { id: sent.id }
      if (sent.status === 'duplicate') told = 'Someone already reported this spot. Your report joined their case.'
    } else setMine([issue, ...mine])
    buzz()
    say(told)
    location.hash = `#mine/${issue.id}`
  }
  const act = async (issue, status, text) => {
    buzz()
    if (LIVE) {
      try { await moveIssue(issue, status, text); await reload(); say(`${issue.title}: ${text}`) } catch (e) { say(e.message) }
      return
    }
    transition(() => setEdits({ ...edits, [issue.id]: { status, updates: [...issue.updates, { at: new Date().toISOString(), by: issue.ward ? `${issue.ward} office` : OFFICE[role], text, status }] } }))
    say(`${issue.title}: ${STATUSES[status]}`)
  }
  const switchRole = (r) => { transition(() => setRole(r)); location.hash = `#${HOME[r]}` }

  if (LIVE && session === undefined) return null
  // The map is public: anyone can see where each verified problem is, signed in or not.
  if (LIVE && session && recovering) return <NewPassword onDone={() => { setRecovering(false); location.hash = ''; say('Password changed.') }} />
  if (LIVE && !session) return rawView === 'map' ? <PublicMap focusId={param} /> : <SignIn />
  if (LIVE && !live) return <Wait err={loadErr?.message} retrying={retrying} onRetry={() => { tries.current = 0; setLoadErr(null); reload() }} />

  return (
    <div className="ad" data-role={role}>
      <Skip />
      <header className="ad-bar">
        <Logo />
        <nav className="ad-tabs" aria-label="App">
          {TABS[role].map(([id, label]) => (
            <a key={id} href={`#${id}`} className="ad-tab" aria-current={view === id ? 'page' : undefined}>{label}</a>
          ))}
        </nav>
        {LIVE ? (
          <div className="ad-account">
            <span className="ad-account__who"><b>{session.user.email}</b><span>{ROLES[role]}</span></span>
            <button type="button" className="ad-account__out" onClick={() => supabase.auth.signOut({ scope: 'local' })}>Sign out</button>
          </div>
        ) : (
          <div className="ad-role" role="radiogroup" aria-label="View as">
            {Object.entries(ROLES).map(([k, v]) => (
              <label key={k} className="ad-role__opt"><input type="radio" name="role" checked={role === k} onChange={() => switchRole(k)} /><span>{v}</span></label>
            ))}
          </div>
        )}
        {role === 'citizen' && <Go current={view === 'report' ? 'page' : undefined} />}
      </header>
      <main className="ad-main" id="main" tabIndex={-1}>
        {view === 'report' && <ReportView onSubmit={addReport} />}
        {view === 'map' && <MapView issues={issues} focusId={param} />}
        {view === 'queue' && <QueueView issues={issues} act={act} />}
        {view === 'overview' && <OverviewView issues={issues} role={role} />}
        {view === 'people' && <PeopleView meId={live?.me.id} say={say} />}
        {view === 'mine' && <IssuesView issues={issues.filter((i) => i.own)} selectedId={param} base="mine" role={role} act={act} />}
        {view === 'issues' && <IssuesView issues={issues} selectedId={param} base="issues" role={role} act={act} />}
      </main>
      <div className="ad-toast-slot" role="status" aria-live="polite">
        {toast && <p key={toast.key} className="ad-toast">{toast.text}</p>}
      </div>
    </div>
  )
}

function StatusChip({ status }) {
  return <span className={`ad-chip ad-chip--${status}`}>{STATUSES[status]}</span>
}

function Severity({ score }) {
  if (score == null) return <span className="ad-sev ad-sev--none">Not scored yet</span>
  return <span className={`ad-sev ad-sev--${sevLevel(score)}`} title={`Severity ${score.toFixed(1)} of 10`}><i style={{ '--k': score / 10 }} />{score.toFixed(1)}</span>
}

function Thumb({ issue, lg }) {
  const [dead, setDead] = useState(false) // the photo host can lose a file: fall back to the category mark
  return issue.photo && !dead
    ? <img className={`ad-cat ad-cat--photo${lg ? ' ad-cat--lg' : ''}`} src={issue.thumb || issue.photo} alt="" onError={() => setDead(true)} />
    : <span className={`ad-cat ad-cat--${issue.status}${lg ? ' ad-cat--lg' : ''}`} aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" dangerouslySetInnerHTML={{ __html: GLYPH[issue.category] ?? P.pin }} />
      </span>
}

// What a ward office can do next from each status.
const NEXT = {
  pending: [['in_progress', 'Start work', 'Crew assigned to the spot.'], ['rejected', 'Reject', 'Not a public issue.']],
  in_progress: [['resolved', 'Mark resolved', 'Fixed and checked on site.']],
  resolved: [['in_progress', 'Reopen', 'Reopened for another visit.']],
  rejected: [['pending', 'Reopen', 'Reopened for review.']],
}
// The reporter reads this, and in live mode a rejection can't be taken back, so it asks first.
const REASONS = ['Not a public issue.', 'Already fixed.', 'The photo does not show the problem.', 'This spot is not run by the city.']
function Actions({ issue, act, small }) {
  const [busy, setBusy] = useState(false)
  const [reject, setReject] = useState(null) // the status a rejection leads to, while its reason is being picked
  const [reason, setReason] = useState(REASONS[0])
  const go = async (to, text) => { setBusy(true); await act(issue, to, text); setBusy(false); setReject(null) }
  const size = small ? ' plate--sm' : ''
  if (reject) return (
    <div className="ad-actions ad-reject">
      <label className="ad-select"><span>Reason, sent to the reporter</span>
        <select autoFocus value={reason} onChange={(e) => setReason(e.target.value)}>{REASONS.map((r) => <option key={r}>{r}</option>)}</select>
      </label>
      <button type="button" className={`plate plate--go${size}`} disabled={busy} onClick={() => go(reject, reason)}>Reject report</button>
      <button type="button" className={`plate plate--line${size}`} disabled={busy} onClick={() => setReject(null)}>Cancel</button>
    </div>
  )
  return (
    <div className="ad-actions">
      {(issue.next ?? NEXT[issue.status]).map(([to, label, text], n) => (
        <button key={to} type="button" className={`plate ${n === 0 ? 'plate--go' : 'plate--line'}${size}`} disabled={busy} onClick={() => (label === 'Reject' ? setReject(to) : go(to, text))}>{label}</button>
      ))}
    </div>
  )
}

function IssuesView({ issues, selectedId, base, role, act }) {
  const [status, setStatus] = useState('all')
  const [category, setCategory] = useState('all')
  const [q, setQ] = useState('')

  const shown = issues.filter((i) =>
    (status === 'all' || i.status === status) &&
    (category === 'all' || i.category === category) &&
    (!q || `${i.title} ${i.area}`.toLowerCase().includes(q.toLowerCase())))
  const selected = selectedId ? issues.find((i) => i.id === selectedId) : shown[0]
  const count = (s) => issues.filter((i) => s === 'all' || i.status === s).length
  const clear = () => { setStatus('all'); setCategory('all'); setQ('') }

  // On a phone the list and the case take turns; coming back returns to the same place in the list.
  const at = useRef(0)
  useLayoutEffect(() => { if (phone()) scrollTo(0, selectedId ? 0 : at.current) }, [selectedId])

  if (base === 'mine' && issues.length === 0 && !selectedId) return (
    <section className="ad-overview" aria-labelledby="list-h">
      <H1 id="list-h" bn="আপনার অভিযোগ" en="Your reports" />
      <div className="ad-start ad-empty">
        <h2 className="ad-start__h">You haven’t reported anything yet.</h2>
        <p>Your reports stay here with their status and what the ward office wrote back.</p>
        <p><a className="link" href="#report">Report your first problem</a></p>
      </div>
    </section>
  )

  return (
    <div className="ad-split" data-open={selectedId ? '' : undefined}>
      <section className="ad-list" aria-labelledby="list-h">
        <div className="ad-list__head">
          {base === 'mine' ? <H1 id="list-h" bn="আপনার অভিযোগ" en="Your reports" />
            : role === 'citizen' ? <H1 id="list-h" bn="আশেপাশের সমস্যা" en="Problems near you" />
            : <H1 id="list-h" bn="সব অভিযোগ" en="All reports" />}
          <label className="ad-search">
            <span className="visually-hidden">Search issues</span>
            <svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="4.5" /><path d="m10.5 10.5 3 3" /></svg>
            <input type="search" placeholder="Search an area or a problem" value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
          <div className="ad-filters" role="group" aria-label="Status">
            {['all', ...Object.keys(STATUSES)].map((s) => (
              <button key={s} type="button" className={`ad-filter ad-filter--${s}`} aria-pressed={status === s} onClick={() => setStatus(s)}>
                {s === 'all' ? 'All' : STATUSES[s]} <em>{count(s)}</em>
              </button>
            ))}
          </div>
          <label className="ad-select">
            <span className="visually-hidden">Category</span>
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="all">All categories</option>
              {Object.entries(CATEGORIES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
        </div>
        {shown.length === 0 ? <p className="ad-empty">Nothing matches these filters. <button type="button" className="ad-textbtn" onClick={clear}>Clear filters</button></p> : (
          <ul className="ad-rows">
            {shown.map((i, n) => (
              <li key={i.id} style={{ '--n': n }}>
                <a className="ad-row" href={`#${base}/${i.id}`} aria-current={selected?.id === i.id ? 'true' : undefined} onClick={() => { at.current = scrollY }}>
                  <Thumb issue={i} />
                  <span className="ad-row__text"><b>{i.title}</b><span>{i.area} · {CATEGORIES[i.category]}{i.reports > 1 ? ` · ${i.reports} reports` : ''} · {caseNo(i.id)}</span></span>
                  <StatusChip status={i.status} />
                  <span className="ad-row__age">{timeAgo(i.created_at)}</span>
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
      {selected ? <IssueDetail key={selected.id} issue={selected} role={role} act={act} base={base} /> : selectedId ? (
        <section className="ad-detail" aria-labelledby="detail-h">
          <a className="ad-back link" href={`#${base}`}>Back to the list</a>
          <h2 id="detail-h" className="ad-h2">We can’t find that case</h2>
          <p className="ad-lead">The link may be wrong, or the ward office has not checked the report yet.</p>
        </section>
      ) : null}
    </div>
  )
}

const STEPS = ['pending', 'in_progress', 'resolved']
const caseNo = (id) => `#${String(id).replace(/^new-/, '').slice(0, 8)}`

function IssueDetail({ issue, role, act, base }) {
  const [history, setHistory] = useState(null)
  const [noPhoto, setNoPhoto] = useState(false)
  useEffect(() => { if (LIVE) loadHistory(issue).then(setHistory, () => {}) }, [issue.raw]) // without it the summary in issue.updates still shows
  const at = issue.status === 'rejected' ? -1 : STEPS.indexOf(issue.status)
  const osm = `https://www.openstreetmap.org/?mlat=${issue.latitude}&mlon=${issue.longitude}#map=18/${issue.latitude}/${issue.longitude}`
  return (
    <section className="ad-detail" aria-labelledby="detail-h">
      <a className="ad-back link" href={`#${base}`}>Back to the list</a>
      <div className="ad-detail__top">
        <Thumb issue={issue} lg />
        <div>
          <p className="ad-meta">Case {caseNo(issue.id)} · {CATEGORIES[issue.category]} · {place(issue)}</p>
          <h2 id="detail-h" className="ad-h2">{issue.title}</h2>
        </div>
      </div>
      {role !== 'citizen' && <Actions issue={issue} act={act} />}
      <dl className="ad-facts">
        <div><dt>Status</dt><dd><StatusChip status={issue.status} /></dd></div>
        <div><dt>Severity</dt><dd><Severity score={issue.severity_score} /></dd></div>
        <div><dt>Reports</dt><dd className="ad-num">{issue.reports}</dd></div>
        <div><dt>Reported</dt><dd>{since(issue.created_at)}</dd></div>
      </dl>
      {issue.photo && (noPhoto ? <p className="ad-meta ad-nophoto">The photo can’t be loaded right now.</p> : <img className="ad-photo" onError={() => setNoPhoto(true)} src={issue.photo} alt={`Photo sent with the report: ${issue.title}`} />)}
      <p className="ad-desc">{issue.description}</p>
      <ol className="ad-steps" aria-label="Progress">
        {issue.status === 'rejected'
          ? <li className="is-done is-rejected">Rejected</li>
          : STEPS.map((s, n) => <li key={s} className={n <= at ? 'is-done' : ''}>{STATUSES[s]}</li>)}
      </ol>
      <h3 className="ad-h3">Updates</h3>
      <ul className="ad-thread">
        {(history ?? issue.updates).map((u, n) => (
          <li key={n} className={u.by === 'Reporter' ? 'is-me' : ''}>
            <span className="ad-thread__by">{u.by} · {since(u.at)}</span>
            <p>{u.text}</p>
          </li>
        ))}
      </ul>
      <p className="ad-links">
        {issue.latitude != null && <a className="link" href={`#map/${issue.id}`}>See it on the map</a>}
        {issue.latitude != null && <a className="link" href={osm} target="_blank" rel="noreferrer">Open in OpenStreetMap</a>}
      </p>
    </section>
  )
}

function MapView({ issues, focusId, readOnly }) {
  const [status, setStatus] = useState(focusId ? 'all' : 'open')
  const located = issues.filter((i) => i.latitude != null && i.longitude != null)
  const shown = located.filter((i) => status === 'all' || (status === 'open' ? ['pending', 'in_progress'].includes(i.status) : i.status === status))
  const pick = (id) => { location.hash = `#map/${id}` }
  // On a phone the list sits under the map, so picking a row would otherwise change something off screen.
  const mapBox = useRef(null)
  const show = (id) => { pick(id); if (phone()) mapBox.current.scrollIntoView({ behavior: reduce() ? 'auto' : 'smooth' }) }
  return (
    <section className="ad-mapview" aria-labelledby="map-h" ref={mapBox}>
      <div className="ad-mapview__side">
        <H1 id="map-h" bn="সমস্যার মানচিত্র" en="Every report, on the map" />
        <p className="ad-meta">Each mark is a case, with its photo and its colour. Tap one to see where it stands. New reports appear once the ward office has checked them.{readOnly && ' You don’t need an account to see this map.'}</p>
        <div className="ad-filters" role="group" aria-label="Show">
          {[['open', 'Open'], ['all', 'All'], ...Object.entries(STATUSES)].map(([k, v]) => (
            <button key={k} type="button" className={`ad-filter ad-filter--${k}`} aria-pressed={status === k} onClick={() => setStatus(k)}>{v}</button>
          ))}
        </div>
        <ul className="ad-maplist">
          {shown.map((i) => (
            <li key={i.id}>
              <button type="button" className="ad-maprow" aria-current={focusId === i.id ? 'true' : undefined} onClick={() => show(i.id)}>
                <i className={`ad-dot ad-dot--${i.status}`} aria-hidden="true" />
                <span><b>{i.title}</b><span>{i.area} · {STATUSES[i.status]}</span></span>
                <Severity score={i.severity_score} />
              </button>
            </li>
          ))}
          {shown.length === 0 && <li className="ad-empty">Nothing to show for this filter.</li>}
        </ul>
      </div>
      <Suspense fallback={<div className="ad-map3d ad-map3d--off"><p>Loading the map</p></div>}>
        <Map3D issues={shown} focusId={focusId} onPick={pick} readOnly={readOnly} />
      </Suspense>
    </section>
  )
}

function QueueView({ issues, act }) {
  const cols = ['pending', 'in_progress', 'resolved']
  const rejected = issues.filter((i) => i.status === 'rejected')
  return (
    <section className="ad-queue" aria-labelledby="queue-h">
      <div className="ad-queue__head">
        <div>
          <H1 id="queue-h" bn="ওয়ার্ডের কাজ" en="Your ward’s queue" />
          <p className="ad-meta">Most serious first. When you move a case, the person who reported it sees the change straight away.</p>
        </div>
        <p className="ad-meta">{rejected.length} rejected</p>
      </div>
      <div className="ad-board">
        {cols.map((c) => <QueueColumn key={c} c={c} list={issues.filter((i) => i.status === c).sort(bySeverity)} act={act} />)}
      </div>
    </section>
  )
}

const FIRST = 20 // cards per column before "Show all", so a long Pending pile doesn't bury the other two on a phone
function QueueColumn({ c, list, act }) {
  const [all, setAll] = useState(false)
  return (
            <section className={`ad-col ad-col--${c}`} aria-labelledby={`col-${c}`}>
              <h2 id={`col-${c}`} className="ad-col__h"><i className={`ad-dot ad-dot--${c}`} aria-hidden="true" />{STATUSES[c]}<em>{list.length}</em></h2>
              <ul className="ad-col__list">
                {(all ? list : list.slice(0, FIRST)).map((i) => (
                  <li key={i.id} className="ad-qcard" style={{ viewTransitionName: `q${i.id.replace(/\W/g, '')}` }}>
                    <a className="ad-qcard__link" href={`#issues/${i.id}`}>
                      <Thumb issue={i} />
                      <span className="ad-row__text"><b>{i.title}</b><span>{place(i)} · {timeAgo(i.created_at)} · {caseNo(i.id)}</span></span>
                    </a>
                    <div className="ad-qcard__foot">
                      <Severity score={i.severity_score} />
                      <Actions issue={i} act={act} small />
                    </div>
                  </li>
                ))}
                {list.length === 0 && <li className="ad-empty">Nothing here.</li>}
              </ul>
              {!all && list.length > FIRST && <button type="button" className="plate plate--line ad-more" onClick={() => setAll(true)}>Show all {list.length}</button>}
            </section>
  )
}

function Stat({ label, value, digits = 0, tone }) {
  return <div className={`ad-stat${tone ? ` ad-stat--${tone}` : ''}`}><dt>{label}</dt><dd className="ad-num">{value.toFixed(digits)}</dd></div>
}

function OverviewView({ issues, role }) {
  const open = issues.filter((i) => ['pending', 'in_progress'].includes(i.status))
  const scored = open.filter((i) => i.severity_score != null)
  const avg = scored.reduce((s, i) => s + i.severity_score, 0) / (scored.length || 1)
  const byCat = Object.keys(CATEGORIES).map((k) => [k, issues.filter((i) => i.category === k).length]).filter(([, n]) => n).sort((a, b) => b[1] - a[1])
  const maxCat = Math.max(1, ...byCat.map(([, n]) => n))
  const wards = [...new Set(issues.map((i) => i.ward).filter(Boolean))].map((w) => {
    const list = issues.filter((i) => i.ward === w)
    const o = list.filter((i) => ['pending', 'in_progress'].includes(i.status))
    return { w, open: o.length, resolved: list.filter((i) => i.status === 'resolved').length, sev: [...o].sort(bySeverity)[0]?.severity_score ?? null }
  }).sort((a, b) => (b.sev ?? -1) - (a.sev ?? -1))
  const urgent = [...open].sort(bySeverity).slice(0, 3)
  return (
    <section className="ad-overview" aria-labelledby="ov-h">
      <H1 id="ov-h" bn="পুরো শহরে" en="Across the city" />
      {issues.length === 0 && (
        <div className="ad-start">
          <h2 className="ad-start__h">No reports yet</h2>
          <p>When people start reporting, the totals, the most serious cases and each ward office’s load appear here.</p>
          {LIVE && role === 'admin' && <p>Meanwhile, give ward offices their accounts: on <a className="link" href="#people">People</a>, set someone’s role to Ward office and pick their ward.</p>}
        </div>
      )}
      <dl className="ad-stats" data-quiet={open.length === 0 || undefined}>
        <Stat label="Open issues" value={open.length} tone="red" />
        <Stat label="In progress" value={issues.filter((i) => i.status === 'in_progress').length} tone="yellow" />
        <Stat label="Resolved" value={issues.filter((i) => i.status === 'resolved').length} tone="green" />
        <Stat label="Average open severity" value={avg} digits={1} />
      </dl>
      <div className="ad-ov-grid">
        <section className="ad-panel" aria-labelledby="ov-urgent">
          <h2 id="ov-urgent" className="ad-panel__h">Most serious open cases</h2>
          {urgent.length === 0 && <p className="ad-panel__empty">No open cases.</p>}
          <ol className="ad-urgent">
            {urgent.map((i) => (
              <li key={i.id}><a className="ad-urgent__row" href={`#issues/${i.id}`}><Thumb issue={i} /><span className="ad-row__text"><b>{i.title}</b><span>{place(i)}</span></span><Severity score={i.severity_score} /></a></li>
            ))}
          </ol>
        </section>
        <section className="ad-panel" aria-labelledby="ov-cat">
          <h2 id="ov-cat" className="ad-panel__h">Reports by type</h2>
          {byCat.length === 0 && <p className="ad-panel__empty">Counts start with the first report.</p>}
          <ul className="ad-bars">
            {byCat.map(([k, n]) => (
              <li key={k}><span>{CATEGORIES[k]}</span><i style={{ '--k': n / maxCat }} /><b className="ad-num">{n}</b></li>
            ))}
          </ul>
        </section>
        <section className="ad-panel ad-panel--wide" aria-labelledby="ov-wards">
          <h2 id="ov-wards" className="ad-panel__h">Ward offices</h2>
          {wards.length === 0 ? <p className="ad-panel__empty">Each office’s open and fixed counts appear once cases reach it.</p> : (
          <table className="ad-table">
            <thead><tr><th scope="col">Office</th><th scope="col">Open</th><th scope="col">Resolved</th><th scope="col">Most serious open</th></tr></thead>
            <tbody>
              {wards.map((r) => (
                <tr key={r.w}><th scope="row">{r.w}</th><td className="ad-num">{r.open}</td><td className="ad-num">{r.resolved}</td><td>{r.open ? <Severity score={r.sev} /> : <span className="ad-meta">None open</span>}</td></tr>
              ))}
            </tbody>
          </table>
          )}
        </section>
      </div>
    </section>
  )
}

// A phone photo is 5 to 12 MB: over the upload limit, slow on mobile data, and it carries the place it was taken.
// Redrawing it at 1600px fixes all three, and throws when the file is not a picture.
async function shrink(file) {
  const img = await createImageBitmap(file)
  const k = Math.min(1, 1600 / Math.max(img.width, img.height))
  const c = Object.assign(document.createElement('canvas'), { width: Math.round(img.width * k), height: Math.round(img.height * k) })
  const ctx = c.getContext('2d')
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, c.width, c.height) // see-through PNGs turn black in a JPEG
  ctx.drawImage(img, 0, 0, c.width, c.height)
  const blob = await new Promise((done) => c.toBlob(done, 'image/jpeg', 0.82))
  if (!blob) throw new Error('empty image')
  return new File([blob], 'photo.jpg', { type: 'image/jpeg' })
}
const dataUrl = (file) => new Promise((done, fail) => { const r = new FileReader(); r.onload = () => done(r.result); r.onerror = fail; r.readAsDataURL(file) })

const EMPTY = { title: '', category: '', description: '', area: '' }

function ReportView({ onSubmit }) {
  const [f, setF] = useState(EMPTY)
  const [photo, setPhoto] = useState(null)
  const [file, setFile] = useState(null)
  const [extra, setExtra] = useState({})
  const [sending, setSending] = useState(false)
  const [sendErr, setSendErr] = useState('')
  const [loc, setLoc] = useState(null)
  const [locMsg, setLocMsg] = useState('')
  const [errors, setErrors] = useState({})
  const [picking, setPicking] = useState(false)
  const fixed = (k) => setErrors(({ [k]: _, ...rest }) => rest)
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); fixed(k === 'area' && !LIVE ? 'where' : k) }
  // Live mode: each category's own fields (backend form_schema: select, boolean, text).
  const catFields = LIVE ? categoryForms().find((c) => c.slug === f.category)?.form_schema.fields ?? [] : []
  const setX = (k, v) => { setExtra({ ...extra, [k]: v }); fixed(`x-${k}`) }

  const locate = () => {
    const failed = (msg) => { setLocMsg(msg); setPicking(true) }
    if (!navigator.geolocation) return failed('This browser cannot share a location. Pick the spot on the map.')
    setLocMsg('Finding your location')
    navigator.geolocation.getCurrentPosition(
      (p) => { setLoc({ latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy }); setLocMsg(''); setPicking(false); fixed('where'); buzz() },
      () => failed('Location was not shared. Allow it in the browser, or pick the spot on the map.'),
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  const pickPhoto = async (e) => {
    const picked = e.target.files?.[0]
    if (!picked) return // cancelled: keep the photo they had
    try {
      const small = await shrink(picked)
      setFile(small)
      setPhoto(await dataUrl(small))
      fixed('photo')
    } catch {
      setFile(null); setPhoto(null)
      setErrors((x) => ({ ...x, photo: 'This file won’t open as a photo. Try a JPG or PNG.' }))
    }
  }

  const submit = async (e) => {
    e.preventDefault()
    const err = {}
    if (!photo) err.photo = 'Add a photo of the problem.'
    if (!f.category) err.category = 'Pick the category that fits best.'
    if (!f.title.trim()) err.title = 'Write a short title, like “Pothole by the bus stop”.'
    if (!loc && !f.area.trim()) err.where = 'Share your location, or write the area.'
    if (LIVE && !loc) err.where = 'Share your location, or pick the spot on the map.'
    for (const fd of catFields) if (fd.required && (extra[fd.key] ?? '') === '') err[`x-${fd.key}`] = `Answer “${fd.label}”.`
    setErrors(err)
    if (Object.keys(err).length) {
      navigator.vibrate?.([10, 40, 10])
      document.getElementById(`r-${Object.keys(err)[0]}`)?.focus()
      return
    }
    setSending(true); setSendErr('')
    try {
      await onSubmit({
        id: `new-${Date.now()}`, own: true, title: f.title.trim(), category: f.category, status: 'pending',
        description: f.description.trim() || f.title.trim(), area: f.area.trim() || (LIVE ? '' : 'Your location'),
        latitude: loc?.latitude ?? null, longitude: loc?.longitude ?? null, severity_score: null, reports: 1,
        created_at: new Date().toISOString(), photo,
        updates: [{ at: new Date().toISOString(), by: 'Reporter', text: 'Report sent with 1 photo.' }],
        file, slug: f.category, // live mode; answers to a category they moved away from stay behind
        fields: Object.fromEntries(catFields.filter((fd) => (extra[fd.key] ?? '') !== '').map((fd) => [fd.key, extra[fd.key]])),
      })
    } catch (e) {
      setSendErr(e.message)
    } finally {
      setSending(false)
    }
  }

  const field = (id) => ({ id: `r-${id}`, 'aria-invalid': errors[id] ? 'true' : undefined, 'aria-describedby': errors[id] ? `r-${id}-err` : undefined })
  const Err = ({ id }) => errors[id] ? <p className="field__error" id={`r-${id}-err`}>{errors[id]}</p> : null

  return (
    <section className="ad-report" aria-labelledby="report-h">
      <H1 id="report-h" bn="সমস্যা জানান" en="Report a problem" />
      <p className="ad-lead">Take a photo, say what it is and show where. It goes to the ward office for that spot, and you can follow it from here.</p>
      <form className="form ad-form" onSubmit={submit} noValidate>
        <div className="ad-photo-field">
          <label htmlFor="r-photo">Photo</label>
          <label className={`ad-drop${photo ? ' has-photo' : ''}`}>
            {photo ? <img src={photo} alt="The photo you picked" /> : <span className="ad-drop__cta"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z" /><circle cx="12" cy="13" r="3.5" /></svg><span lang="bn">ছবি তুলুন</span> Take or choose a photo</span>}
            <input {...field('photo')} type="file" accept="image/*" capture="environment" onChange={pickPhoto} />
          </label>
          <Err id="photo" />
        </div>
        <div className="ad-form__cols">
          <fieldset className="field ad-cats">
            <legend>Category</legend>
            <div className="ad-cats__grid">
              {Object.entries(CATEGORIES).map(([k, v], n) => (
                <label key={k} className={`ad-catpick ad-cat--${k}`}>
                  <input type="radio" name="category" value={k} checked={f.category === k} onChange={set('category')} {...(n === 0 ? field('category') : {})} />
                  <span>{v}</span>
                </label>
              ))}
            </div>
            <Err id="category" />
          </fieldset>
          {catFields.map((fd) => (
            <div className="field" key={fd.key}>
              <label htmlFor={`r-x-${fd.key}`}>{fd.label}</label>
              {fd.type === 'text'
                ? <input {...field(`x-${fd.key}`)} type="text" value={extra[fd.key] ?? ''} onChange={(e) => setX(fd.key, e.target.value)} />
                : (
                  <select {...field(`x-${fd.key}`)} value={fd.type === 'boolean' ? String(extra[fd.key] ?? '') : extra[fd.key] ?? ''}
                    onChange={(e) => setX(fd.key, fd.type === 'boolean' ? (e.target.value === '' ? '' : e.target.value === 'true') : e.target.value)}>
                    <option value="">Choose</option>
                    {fd.type === 'boolean'
                      ? [['true', 'Yes'], ['false', 'No']].map(([v, l]) => <option key={v} value={v}>{l}</option>)
                      : fd.options.map((o) => <option key={o} value={o}>{o}</option>)}
                  </select>
                )}
              <Err id={`x-${fd.key}`} />
            </div>
          ))}
          <div className="field">
            <label htmlFor="r-title">Title</label>
            <input {...field('title')} type="text" maxLength={255} value={f.title} onChange={set('title')} autoComplete="off" />
            <Err id="title" />
          </div>
          <div className="field">
            <label htmlFor="r-description">What you saw</label>
            <textarea id="r-description" rows={3} maxLength={5000} value={f.description} onChange={set('description')} />
          </div>
          <div className="field">
            <label htmlFor="r-where">Where</label>
            <div className="ad-where">
              <button {...field('where')} type="button" className={`plate plate--line${loc ? ' is-set' : ''}`} onClick={locate}>{loc ? (loc.accuracy == null ? 'Spot picked' : 'Location shared') : 'Use my location'}</button>
              <button type="button" className="plate plate--line" aria-expanded={picking} onClick={() => setPicking(!picking)}>{picking ? 'Close the map' : 'Pick on the map'}</button>
            </div>
            {picking && (
              <Suspense fallback={<p className="ad-hint">Loading the map</p>}>
                <p className="ad-hint">Move the map until the pin is on the spot.</p>
                <PinMap start={loc} onMove={(p) => { setLoc(p); setLocMsg(''); fixed('where') }} />
              </Suspense>
            )}
            {loc && <p className="ad-hint">{loc.accuracy == null ? 'Pinned on the map.' : `Pinned within ${Math.round(loc.accuracy)} m.`}</p>}
            <input type="text" maxLength={255} aria-label="Area, if you do not share your location" placeholder={LIVE ? 'Area or landmark (optional)' : 'Or write the area'} value={f.area} onChange={set('area')} />
            {locMsg && <p className="ad-hint" role="status">{locMsg}</p>}
            <Err id="where" />
          </div>
        <div className="acts"><button className="plate plate--go plate--lg" type="submit" disabled={sending}>{sending ? 'Sending' : <><span lang="bn">পাঠান</span> Send report</>}</button></div>
        <p className="form__status" role="status">{sendErr || (Object.keys(errors).length ? `${Object.keys(errors).length} field${Object.keys(errors).length > 1 ? 's' : ''} to fix.` : '')}</p>
        </div>
      </form>
    </section>
  )
}

// Live mode only: Supabase Auth email + password. New accounts are citizens (migration 009).
const Eye = ({ open }) => (
  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" /><circle cx="12" cy="12" r="3" />
    {!open && <path d="M4 4l16 16" />}
  </svg>
)

function AuthBrand() {
  return (
    <aside className="ad-auth__brand">
      <Logo />
      <div className="ad-auth__pitch">
        <p className="bi bi--l"><span className="bi__bn" lang="bn">রাস্তা ভাঙলে, যারা সারায় তাদের জানান।</span><span className="bi__en">When a road breaks, tell the people who fix it.</span></p>
        <p className="ad-auth__lead">AmarDesh sends your photo and the spot to the ward office responsible for it, one of Dhaka’s 129, and shows everyone what happens next.</p>
      </div>
      <Shapla className="ad-auth__shapla" />
    </aside>
  )
}

const authError = ({ message, status }) =>
  message === 'Invalid login credentials' ? 'That email and password do not match. Check both and try again.'
    : !status ? 'Could not reach the sign-in service. Check your connection and try again.' : message

// Opened from the link in a password-reset email: signed in, but only here to pick a new password.
function NewPassword({ onDone }) {
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setErr('')
    const { error } = await supabase.auth.updateUser({ password })
    setBusy(false)
    if (error) setErr(authError(error)); else onDone()
  }
  return (
    <div className="ad ad-auth">
      <AuthBrand />
      <main className="ad-auth__main" id="main" tabIndex={-1}>
        <form className="ad-auth__form" onSubmit={submit}>
          <h1 className="ad-auth__title">Set a new password</h1>
          <div className="field">
            <label htmlFor="n-password">New password</label>
            <input id="n-password" type="password" autoComplete="new-password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} aria-describedby="n-hint" />
            <span id="n-hint" className="ad-auth__hint">At least 8 characters.</span>
          </div>
          <button className="plate plate--go plate--lg ad-auth__go" type="submit" disabled={busy}>{busy ? 'One moment' : 'Save password'}</button>
          <p className="ad-auth__msg ad-auth__msg--bad" role="status">{err}</p>
        </form>
      </main>
    </div>
  )
}

function SignIn() {
  const [mode, setMode] = useState('in')
  const [f, setF] = useState({ name: '', email: '', password: '' })
  const [show, setShow] = useState(false)
  const [msg, setMsg] = useState(DEAD_LINK ? { bad: true, text: 'That link has expired or was already used. Ask for a new one.' } : null)
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const switchTo = (m) => { setMode(m); setMsg(null) }
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setMsg(null)
    const { email, password } = f
    const back = location.href.split('#')[0]
    if (mode === 'forgot') {
      const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: back })
      setBusy(false)
      return setMsg(error ? { bad: true, text: authError(error) } : { text: `If ${email} has an account, a link to set a new password is on its way.` })
    }
    const { data, error } = mode === 'in'
      ? await supabase.auth.signInWithPassword({ email, password })
      : await supabase.auth.signUp({ email, password, options: { data: { full_name: f.name.trim() }, emailRedirectTo: back } })
    setBusy(false)
    if (error) return setMsg({ bad: true, text: authError(error) })
    if (mode === 'up' && !data.session) setMsg({ text: `We sent a confirmation link to ${email}. Open it, then sign in here.` })
  }
  return (
    <div className="ad ad-auth">
      <AuthBrand />
      <main className="ad-auth__main" id="main" tabIndex={-1}>
        <form className="ad-auth__form" onSubmit={submit} noValidate={false}>
          <div className="ad-seg" role="group" aria-label="Account" data-mode={mode}>
            <button type="button" className="ad-seg__opt" aria-pressed={mode === 'in'} onClick={() => switchTo('in')}>Sign in</button>
            <button type="button" className="ad-seg__opt" aria-pressed={mode === 'up'} onClick={() => switchTo('up')}>Create account</button>
          </div>
          <div className="ad-auth__head" key={mode}>
            <h1 className="ad-auth__title">{{ in: 'Sign in', up: 'Create an account', forgot: 'Reset your password' }[mode]}</h1>
            <p className="ad-auth__sub">{{ in: 'Report problems and follow the cases near you.', up: 'Free for anyone in Dhaka.', forgot: 'We’ll email you a link to set a new one.' }[mode]}</p>
          </div>
          {mode === 'up' && (
            <div className="field ad-enter"><label htmlFor="s-name">Your name</label><input id="s-name" type="text" autoComplete="name" value={f.name} onChange={set('name')} required /></div>
          )}
          <div className="field"><label htmlFor="s-email">Email</label><input id="s-email" type="email" autoComplete="email" inputMode="email" value={f.email} onChange={set('email')} required /></div>
          {mode !== 'forgot' && <div className="field">
            <label htmlFor="s-password">Password</label>
            <div className="ad-pass">
              <input id="s-password" type={show ? 'text' : 'password'} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} minLength={8} value={f.password} onChange={set('password')} required aria-describedby={mode === 'up' ? 's-pass-hint' : undefined} />
              <button type="button" className="ad-pass__eye" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'} aria-pressed={show}><Eye open={!show} /></button>
            </div>
            {mode === 'up' && <span id="s-pass-hint" className="ad-auth__hint">At least 8 characters.</span>}
            {mode === 'in' && <button type="button" className="ad-textbtn" onClick={() => switchTo('forgot')}>Forgot your password?</button>}
          </div>}
          <button className="plate plate--go plate--lg ad-auth__go" type="submit" disabled={busy}>{busy ? 'One moment' : { in: 'Sign in', up: 'Create account', forgot: 'Send the link' }[mode]}</button>
          <p className={`ad-auth__msg${msg?.bad ? ' ad-auth__msg--bad' : ''}`} role="status">{msg?.text}</p>
          <p className="ad-auth__public"><a href="#map">See the public map</a> without an account.</p>
        </form>
      </main>
    </div>
  )
}

// Signed out on #map: the public map, read-only, with a way in.
function PublicMap({ focusId }) {
  const [issues, setIssues] = useState(null)
  const [err, setErr] = useState(null)
  const load = () => loadPublic().then((d) => { setIssues(d); setErr(null) }, setErr)
  useEffect(() => { load() }, [])
  // a sleeping free server: retry every 8s while it wakes
  useEffect(() => { if (!err?.retry) return; const t = setTimeout(load, 8000); return () => clearTimeout(t) }, [err])
  return (
    <div className="ad">
      <Skip />
      <header className="ad-bar">
        <Logo />
        <nav className="ad-tabs" aria-label="App"><a href="#map" className="ad-tab" aria-current="page">Public map</a></nav>
        <a className="plate plate--go ad-go" href="#">Sign in to report</a>
      </header>
      <main className="ad-main" id="main" tabIndex={-1}>
        {issues ? <MapView issues={issues} focusId={focusId} readOnly /> : (
          <p className="ad-panel__empty" role="status">{err && !err.retry ? err.message : 'Loading the map. The server sleeps when nobody is using it, and can take a minute to wake.'}{err && !err.retry && <> <button type="button" className="ad-textbtn" onClick={() => { setErr(null); load() }}>Try again</button></>}</p>
        )}
      </main>
    </div>
  )
}

// Signed in, waiting for the API. Render's free tier sleeps, so the first request can take a minute.
function Wait({ err, retrying, onRetry }) {
  const [slow, setSlow] = useState(false)
  useEffect(() => { const t = setTimeout(() => setSlow(true), 3000); return () => clearTimeout(t) }, [])
  const waking = !err || retrying
  return (
    <div className="ad ad-wait">
      <div className="ad-wait__box" role="status" aria-live="polite">
        <Shapla className="ad-wait__mark" />
        <h1 className="ad-wait__h">{waking ? (slow ? 'Starting the server' : 'Loading cases') : 'Something went wrong'}</h1>
        <p className="ad-wait__p">{waking
          ? (slow ? 'The server sleeps when nobody is using it. It takes up to a minute to wake; this page carries on by itself.' : 'Loading cases, wards and your account.')
          : err}</p>
        {waking ? <span className="ad-wait__bar" aria-hidden="true"><i /></span> : (
          <div className="acts">
            <button type="button" className="plate plate--go" onClick={onRetry}>Try again</button>
            <button type="button" className="plate plate--line" onClick={() => supabase.auth.signOut({ scope: 'local' })}>Sign out</button>
          </div>
        )}
      </div>
    </div>
  )
}

// Live mode, admins only: everyone's role. Ward office accounts need a jurisdiction.
const ROLE_NAMES = { ...ROLES, business: 'Business' }
const PLURAL = { citizen: 'citizens', authority: 'ward offices', admin: 'admins', business: 'businesses' }
function PeopleView({ meId, say }) {
  const [users, setUsers] = useState(null)
  const [err, setErr] = useState('')
  const [draft, setDraft] = useState({})
  const [saving, setSaving] = useState(null)
  const [q, setQ] = useState('')
  const wards = wardsList()
  useEffect(() => { listUsers().then(setUsers, (e) => setErr(e.message)) }, [])
  const edit = (u, k, v) => setDraft({ ...draft, [u.id]: { role: u.role, jurisdiction_id: u.jurisdiction_id ?? '', ...draft[u.id], [k]: v } })
  const save = async (u) => {
    const d = draft[u.id]
    setSaving(u.id)
    try {
      const r = await setUserRole(u.id, d.role, d.role === 'authority' ? d.jurisdiction_id || null : null)
      setUsers(users.map((x) => (x.id === u.id ? { ...x, ...r } : x)))
      setDraft({ ...draft, [u.id]: undefined })
      say(`${u.full_name || u.email} is now ${ROLE_NAMES[r.role]}.`)
    } catch (e) { say(e.message) }
    setSaving(null)
  }
  const needle = q.trim().toLowerCase()
  const shown = (users ?? []).filter((u) => !needle || `${u.full_name ?? ''} ${u.email}`.toLowerCase().includes(needle))
  const count = (r) => (users ?? []).filter((u) => u.role === r).length
  return (
    <section className="ad-overview ad-people" aria-labelledby="pp-h">
      <div className="ad-people__top">
        <div>
          <H1 id="pp-h" bn="মানুষ" en="People" />
          {users && <p className="ad-people__sum ad-num">{users.length} {users.length === 1 ? 'account' : 'accounts'}: {Object.keys(PLURAL).filter(count).map((r) => `${count(r)} ${count(r) === 1 ? ROLE_NAMES[r].toLowerCase() : PLURAL[r]}`).join(', ')}</p>}
        </div>
        <label className="ad-search ad-people__search">
          <span className="visually-hidden">Find a person</span>
          <input type="search" placeholder="Find by name or email" value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
      </div>
      {!users ? <p className="ad-panel__empty" role="status">{err || 'Loading people'}</p> : (
        <div className="ad-panel ad-people__panel">
          {shown.length === 0 && <p className="ad-panel__empty">Nobody matches “{q}”.</p>}
          <ul className="ad-people__list">
            {shown.map((u) => {
              const d = draft[u.id] ?? { role: u.role, jurisdiction_id: u.jurisdiction_id ?? '' }
              const self = u.id === meId
              const name = u.full_name || u.email
              return (
                <li key={u.id} className="ad-person">
                  <span className="ad-person__av" aria-hidden="true">{initials(name)}</span>
                  <span className="ad-person__who"><b>{name}{self && <span className="ad-person__you">You</span>}</b>{u.full_name && <span>{u.email}</span>}</span>
                  <label className="ad-person__field">
                    <span>Role</span>
                    <select value={d.role} disabled={self} onChange={(e) => edit(u, 'role', e.target.value)} aria-label={`Role for ${name}`}>
                      {Object.entries(ROLE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </label>
                  {d.role === 'authority' ? (
                    <label className="ad-person__field">
                    <span>Ward office</span>
                      <select value={d.jurisdiction_id} onChange={(e) => edit(u, 'jurisdiction_id', e.target.value)} aria-label={`Ward office for ${name}`}>
                        <option value="">Choose a ward</option>
                        {wards.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
                      </select>
                    </label>
                  ) : <span className="ad-person__none" />}
                  <span className="ad-person__act">
                    {!self && draft[u.id] && (
                      <button type="button" className="plate plate--go plate--sm" disabled={saving === u.id || (d.role === 'authority' && !d.jurisdiction_id)} onClick={() => save(u)}>Save role</button>
                    )}
                  </span>
                </li>
              )
            })}
          </ul>
        </div>
      )}
    </section>
  )
}

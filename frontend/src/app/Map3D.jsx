import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { STATUSES, GLYPH, P } from './data.js'
import { STYLE } from './mapStyle.js'

// One photo tag per issue, pinned at its spot. Built with DOM nodes, not HTML strings: titles come from users.
// MapLibre writes its position into the marker's inline transform, and CSS `scale`/`rotate` compose on top of
// that transform, so they would scale the map position too. The marker is a bare wrapper; all motion lives on the button.
function tag(i, onPick) {
  const mark = document.createElement('div')
  mark.className = 'ad-mark'
  const el = mark.appendChild(document.createElement('button'))
  el.type = 'button'
  el.className = `ad-tag ad-tag--${i.status}`
  el.setAttribute('aria-label', `Case #${String(i.id).slice(0, 8)}: ${i.title}, ${i.area}, ${STATUSES[i.status]}`)
  if (i.thumb || i.photo) {
    const img = el.appendChild(document.createElement('img'))
    img.src = i.thumb || i.photo; img.alt = ''; img.width = 56; img.height = 56; img.loading = 'lazy'; img.decoding = 'async'
  } else {
    const c = el.appendChild(document.createElement('span'))
    c.className = 'ad-tag__cat'
    c.innerHTML = `<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${GLYPH[i.category] ?? P.pin}</svg>`
  }
  el.addEventListener('click', (e) => { e.stopPropagation(); onPick.current?.(i.id) })
  return mark
}

// Worst status wins a group's colour: a pile with one waiting case still reads as waiting.
const RANK = ['pending', 'in_progress', 'assigned', 'verified', 'resolved', 'rejected']
const GROUP_PX = 66 // a tag plus its stacked plate: closer than this on screen they overlap, so they share one numbered tag
const GROUP_UNTIL = 15 // from this zoom on every tag stands alone: same-spot reports split, and a picked case (flown to 15.4+) always shows

function group(cases, onOpen) {
  const mark = document.createElement('div')
  mark.className = 'ad-mark'
  mark.setAttribute('role', 'none')
  const el = mark.appendChild(document.createElement('button'))
  el.type = 'button'
  const worst = cases.map((c) => c.status).sort((a, b) => RANK.indexOf(a) - RANK.indexOf(b))[0]
  el.className = `ad-tag ad-tag--group ad-tag--${worst}`
  el.setAttribute('aria-label', `${cases.length} cases here. Zoom in to see them`)
  const n = el.appendChild(document.createElement('span'))
  n.className = 'ad-tag__cat'
  n.textContent = cases.length
  el.addEventListener('click', (e) => { e.stopPropagation(); onOpen() })
  return mark
}

// The card sits just above the selected tag (58px tag + 8px pointer, scaled 1.15 = 76px, plus the 5px ring and a small gap).
// When MapLibre flips the card below or beside the spot, it hugs the point instead of keeping the tall offset.
const POP_OFFSET = { bottom: [0, -92], 'bottom-left': [0, -92], 'bottom-right': [0, -92], top: [0, 8], 'top-left': [0, 8], 'top-right': [0, 8], left: [40, -38], right: [-40, -38] }

export default function Map3D({ issues, focusId, onPick, compact = false, readOnly = false }) {
  const box = useRef(null)
  const map = useRef(null)
  const popup = useRef(null)
  const tags = useRef(new Map())
  const pick = useRef(onPick)
  const ready = useRef(false) // m.loaded() turns false again whenever tiles stream in, so it cannot tell 'load' has fired
  const focus = useRef(focusId)
  const regroup = useRef(() => {})
  const [failed, setFailed] = useState(false)
  const pts = issues.filter((i) => i.latitude != null && i.longitude != null)
  pick.current = onPick
  focus.current = focusId
  // MapView hands over a freshly filtered array every render. Keyed on the array, picking a tag rebuilt every marker,
  // so all tags vanished and dropped in again. Keyed on what a tag shows, they only rebuild when a case changes.
  const sig = pts.map((i) => `${i.id}:${i.status}:${i.latitude}:${i.longitude}:${i.thumb || i.photo || ''}`).join('|')

  useEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    let m
    try {
      m = new maplibregl.Map({ container: box.current, style: STYLE, center: [90.39, 23.8], zoom: 10.4, pitch: 0, maxPitch: 75, attributionControl: { compact: true }, cooperativeGestures: compact })
    } catch {
      setFailed(true) // no WebGL: the list beside the map still works
      return
    }
    map.current = m
    m.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right')
    m.on('load', () => {
      ready.current = true
      if (pts.length) {
        const b = new maplibregl.LngLatBounds()
        pts.forEach((i) => b.extend([i.longitude, i.latitude]))
        m.fitBounds(b, { padding: 80, duration: 0 })
      }
      // the camera leans in once the tiles are in; tags stay upright
      m.easeTo({ pitch: 42, bearing: -12, zoom: m.getZoom() + 0.3, duration: reduce ? 0 : 1600, easing: (t) => 1 - Math.pow(1 - t, 3) })
    })
    return () => m.remove()
  }, [])

  useEffect(() => {
    const m = map.current
    if (!m) return
    tags.current.clear()
    const marks = pts.map((i, n) => {
      const mark = tag(i, pick)
      const el = mark.firstChild
      el.style.setProperty('--n', Math.min(n, 12))
      el.classList.toggle('is-on', i.id === focusId)
      tags.current.set(i.id, el)
      mark.setAttribute('role', 'none') // MapLibre would make the wrapper a second "Map marker" button around ours
      const k = new maplibregl.Marker({ element: mark, anchor: 'bottom' }).setLngLat([i.longitude, i.latitude]).addTo(m)
      mark.removeAttribute('aria-label')
      return { i, mark, k }
    })

    // Overlapping tags fold into one numbered tag; tapping it zooms until they stand apart.
    // ponytail: greedy O(n²) screen-space pass on moveend, fine for the 500 the public map loads; past a few
    // thousand, switch to a clustered GeoJSON source. A group whose members did not change keeps its node,
    // so panning never replays its entrance.
    let groups = new Map()
    regroup.current = () => {
      const zoomedIn = m.getZoom() >= GROUP_UNTIL
      // the picked case folds in too (a tag left on top hid the count); its stack wears the ring and the card waits
      const free = marks
      const at = new Map(free.map((x) => [x, m.project([x.i.longitude, x.i.latitude])]))
      const used = new Set()
      const next = new Map()
      marks.forEach((x) => x.mark.classList.remove('is-grouped'))
      for (const a of zoomedIn ? [] : free) {
        if (used.has(a)) continue
        const near = free.filter((b) => !used.has(b) && at.get(a).dist(at.get(b)) < GROUP_PX)
        if (near.length < 2) continue
        near.forEach((b) => { used.add(b); b.mark.classList.add('is-grouped') })
        const key = near.map((b) => b.i.id).join()
        let g = groups.get(key)
        if (!g) {
          const bounds = new maplibregl.LngLatBounds()
          near.forEach((b) => bounds.extend([b.i.longitude, b.i.latitude]))
          const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
          const open = () => m.fitBounds(bounds, { padding: 120, maxZoom: GROUP_UNTIL + 0.5, duration: reduce ? 0 : 700 })
          g = new maplibregl.Marker({ element: group(near.map((b) => b.i), open), anchor: 'bottom' })
            .setLngLat([a.i.longitude, a.i.latitude]).addTo(m) // on its first case, not the average: averages drift into the next group
          g.getElement().removeAttribute('aria-label')
        }
        g.getElement().firstChild.classList.toggle('is-on', near.some((b) => b.i.id === focus.current))
        next.set(key, g)
        groups.delete(key)
      }
      groups.forEach((g) => g.remove())
      groups = next
      popup.current?.getElement()?.classList.toggle('is-grouped', !!tags.current.get(focus.current)?.parentElement.classList.contains('is-grouped'))
    }
    m.on('moveend', regroup.current)
    regroup.current()
    return () => {
      m.off('moveend', regroup.current)
      marks.forEach((x) => x.k.remove())
      groups.forEach((g) => g.remove())
      box.current?.classList.add('is-settled') // tags drop in when the map opens, not again on every filter
    }
  }, [sig])

  const shown = pts.some((p) => p.id === focusId) // a filter can hide the picked case; its card goes with it
  useEffect(() => {
    const m = map.current
    const i = pts.find((p) => p.id === focusId)
    popup.current?.remove()
    tags.current.forEach((el, id) => el.classList.toggle('is-on', id === focusId))
    regroup.current() // the picked tag always stands on its own, even inside a group
    if (!m || !i) return
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    // a direct link (#map/2041) arrives before the map has loaded: fly once it has, after the intro tilt is set up
    // the card rises out of its tag once the camera has landed, instead of riding across the screen during the flight
    const show = () => {
      // built with DOM nodes, not HTML strings: titles can come from users
      const el = document.createElement('div')
      el.className = 'ad-pop'
      const b = el.appendChild(document.createElement('b')); b.textContent = i.title
      const s = el.appendChild(document.createElement('span')); s.textContent = `#${String(i.id).slice(0, 8)} · ${i.area} · ${STATUSES[i.status]}`
      if (!readOnly) { const a = el.appendChild(document.createElement('a')); a.href = `#issues/${i.id}`; a.textContent = 'Open the issue' }
      popup.current = new maplibregl.Popup({ offset: POP_OFFSET, closeButton: false, focusAfterOpen: false, maxWidth: '260px' }).setLngLat([i.longitude, i.latitude]).setDOMContent(el).addTo(m)
    }
    // a drag mid-flight ends the move too, so the card still shows.
    // The camera only pans and zooms in: turning or tilting it on every pick swung the whole map round,
    // so the picked tag seemed to wander off across the screen.
    const fly = () => {
      m.flyTo({ center: [i.longitude, i.latitude], zoom: Math.max(m.getZoom(), 15.4), duration: reduce ? 0 : 1200, essential: false })
      if (reduce) show(); else m.once('moveend', show)
    }
    if (ready.current) fly(); else m.once('load', fly)
    return () => { m.off('load', fly); m.off('moveend', show) }
  }, [focusId, shown])

  if (failed) return <div className="ad-map3d ad-map3d--off"><p>This browser cannot draw the map. The list shows every issue.</p></div>
  return <div ref={box} className={`ad-map3d${compact ? ' ad-map3d--compact' : ''}`} role="region" aria-label="Map of reported issues, one photo tag per issue" />
}

import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { STATUSES } from './data.js'

// OSM raster tiles. ponytail: tile.openstreetmap.org is fine for a demo; production traffic needs its own tile host.
const STYLE = {
  version: 8,
  sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, maxzoom: 19, attribution: '© OpenStreetMap contributors' } },
  layers: [
    { id: 'bg', type: 'background', paint: { 'background-color': '#e9e4d2' } },
    { id: 'osm', type: 'raster', source: 'osm', paint: { 'raster-saturation': -0.55, 'raster-brightness-min': 0.08 } },
  ],
}

// Category glyphs for issues sent without a photo (static markup, no user data).
const P = {
  road: '<path d="M8 21 11 3M16 21 13 3M12 7v2M12 13v2"/>',
  bin: '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
  drop: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
  bulb: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/>',
  tree: '<path d="M12 21v-6M12 3 6 13h12z"/>',
  fire: '<path d="M12 21a6 6 0 0 0 6-6c0-4-3-6-4-10-1 3-3 4-3 6-1-1-2-2-2-4-2 2-3 5-3 8a6 6 0 0 0 6 6z"/>',
  pin: '<path d="M12 21s7-6.3 7-11.5a7 7 0 0 0-14 0C5 14.7 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
}
const GLYPH = { pothole: P.road, broken_road: P.road, garbage: P.bin, flood: P.drop, water_leak: P.drop, broken_light: P.bulb, fallen_tree: P.tree, fire: P.fire }

// One photo tag per issue, pinned at its spot. Built with DOM nodes, not HTML strings: titles come from users.
function tag(i, onPick) {
  const el = document.createElement('button')
  el.type = 'button'
  el.className = `ad-tag ad-tag--${i.status}`
  el.setAttribute('aria-label', `${i.title}, ${i.area}, ${STATUSES[i.status]}`)
  if (i.photo) {
    const img = el.appendChild(document.createElement('img'))
    img.src = i.photo; img.alt = ''; img.width = 56; img.height = 56; img.loading = 'lazy'; img.decoding = 'async'
  } else {
    const c = el.appendChild(document.createElement('span'))
    c.className = 'ad-tag__cat'
    c.innerHTML = `<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${GLYPH[i.category] ?? P.pin}</svg>`
  }
  el.addEventListener('click', (e) => { e.stopPropagation(); onPick.current?.(i.id) })
  return el
}

export default function Map3D({ issues, focusId, onPick, compact = false, readOnly = false }) {
  const box = useRef(null)
  const map = useRef(null)
  const popup = useRef(null)
  const tags = useRef(new Map())
  const pick = useRef(onPick)
  const [failed, setFailed] = useState(false)
  const pts = issues.filter((i) => i.latitude != null && i.longitude != null)
  pick.current = onPick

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
      const el = tag(i, pick)
      el.style.setProperty('--n', Math.min(n, 12))
      el.classList.toggle('is-on', i.id === focusId)
      tags.current.set(i.id, el)
      return new maplibregl.Marker({ element: el, anchor: 'bottom' }).setLngLat([i.longitude, i.latitude]).addTo(m)
    })
    return () => marks.forEach((k) => k.remove())
  }, [issues])

  useEffect(() => {
    const m = map.current
    const i = pts.find((p) => p.id === focusId)
    popup.current?.remove()
    tags.current.forEach((el, id) => el.classList.toggle('is-on', id === focusId))
    if (!m || !i) return
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    // a direct link (#map/2041) arrives before the map has loaded: fly once it has, after the intro tilt is set up
    const fly = () => m.flyTo({ center: [i.longitude, i.latitude], zoom: 15.4, pitch: 60, bearing: m.getBearing() - 35, duration: reduce ? 0 : 2200, essential: false })
    if (m.loaded()) fly(); else m.once('load', fly)
    // built with DOM nodes, not HTML strings: titles can come from users
    const el = document.createElement('div')
    el.className = 'ad-pop'
    const b = el.appendChild(document.createElement('b')); b.textContent = i.title
    const s = el.appendChild(document.createElement('span')); s.textContent = `${i.area} · ${STATUSES[i.status]}`
    if (!readOnly) { const a = el.appendChild(document.createElement('a')); a.href = `#issues/${i.id}`; a.textContent = 'Open the issue' }
    popup.current = new maplibregl.Popup({ offset: 76, closeButton: false, maxWidth: '260px' }).setLngLat([i.longitude, i.latitude]).setDOMContent(el).addTo(m)
  }, [focusId])

  if (failed) return <div className="ad-map3d ad-map3d--off"><p>This browser cannot draw the map. The list shows every issue.</p></div>
  return <div ref={box} className={`ad-map3d${compact ? ' ad-map3d--compact' : ''}`} role="region" aria-label="Map of reported issues, one photo tag per issue" />
}

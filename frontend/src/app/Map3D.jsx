import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { STATUS_COLOUR, STATUSES } from './data.js'

// OSM raster tiles. ponytail: tile.openstreetmap.org is fine for a demo; production traffic needs its own tile host.
const STYLE = {
  version: 8,
  sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, maxzoom: 19, attribution: '© OpenStreetMap contributors' } },
  layers: [
    { id: 'bg', type: 'background', paint: { 'background-color': '#e9e4d2' } },
    { id: 'osm', type: 'raster', source: 'osm', paint: { 'raster-saturation': -0.55, 'raster-brightness-min': 0.08 } },
  ],
}

const D = 0.0007 // half a column's footprint in degrees, about 75 m
const geo = (issues) => ({
  type: 'FeatureCollection',
  features: issues.map((i) => ({
    type: 'Feature',
    properties: { id: i.id, sev: Math.max(1, i.severity_score), c: STATUS_COLOUR[i.status] },
    geometry: { type: 'Polygon', coordinates: [[[i.longitude - D, i.latitude - D], [i.longitude + D, i.latitude - D], [i.longitude + D, i.latitude + D], [i.longitude - D, i.latitude + D], [i.longitude - D, i.latitude - D]]] },
  })),
})
const dots = (issues) => ({
  type: 'FeatureCollection',
  features: issues.map((i) => ({ type: 'Feature', properties: { id: i.id, c: STATUS_COLOUR[i.status] }, geometry: { type: 'Point', coordinates: [i.longitude, i.latitude] } })),
})

export default function Map3D({ issues, focusId, onPick, compact = false }) {
  const box = useRef(null)
  const map = useRef(null)
  const popup = useRef(null)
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
      m.addSource('cols', { type: 'geojson', data: geo(pts) })
      m.addSource('dots', { type: 'geojson', data: dots(pts) })
      m.addLayer({ id: 'glow', type: 'circle', source: 'dots', paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 10, 15, 26], 'circle-color': ['get', 'c'], 'circle-opacity': 0.22, 'circle-blur': 0.6 } })
      m.addLayer({ id: 'cols', type: 'fill-extrusion', source: 'cols', paint: { 'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-height': ['interpolate', ['linear'], ['zoom'], 11, ['*', ['get', 'sev'], 240], 14, ['*', ['get', 'sev'], 40], 16, ['*', ['get', 'sev'], 12]], 'fill-extrusion-opacity': 0.92, 'fill-extrusion-vertical-gradient': true } })
      m.addLayer({ id: 'dots', type: 'circle', source: 'dots', paint: { 'circle-radius': 5, 'circle-color': ['get', 'c'], 'circle-stroke-color': '#0b3b2c', 'circle-stroke-width': 2 } })
      if (pts.length) {
        const b = new maplibregl.LngLatBounds()
        pts.forEach((i) => b.extend([i.longitude, i.latitude]))
        m.fitBounds(b, { padding: 60, duration: 0 })
      }
      // the camera tips over into 3D once the tiles are in
      m.easeTo({ pitch: 58, bearing: -24, zoom: m.getZoom() + 0.3, duration: reduce ? 0 : 2600, easing: (t) => 1 - Math.pow(1 - t, 3) })
    })
    for (const layer of ['cols', 'dots']) {
      m.on('click', layer, (e) => pick.current?.(e.features[0].properties.id))
      m.on('mouseenter', layer, () => { m.getCanvas().style.cursor = 'pointer' })
      m.on('mouseleave', layer, () => { m.getCanvas().style.cursor = '' })
    }
    return () => m.remove()
  }, [])

  useEffect(() => {
    const m = map.current
    if (!m?.getSource('cols')) return
    m.getSource('cols').setData(geo(pts))
    m.getSource('dots').setData(dots(pts))
  }, [issues])

  useEffect(() => {
    const m = map.current
    const i = pts.find((p) => p.id === focusId)
    popup.current?.remove()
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
    const a = el.appendChild(document.createElement('a')); a.href = `#issues/${i.id}`; a.textContent = 'Open the issue'
    popup.current = new maplibregl.Popup({ offset: 18, closeButton: false, maxWidth: '260px' }).setLngLat([i.longitude, i.latitude]).setDOMContent(el).addTo(m)
  }, [focusId])

  if (failed) return <div className="ad-map3d ad-map3d--off"><p>This browser cannot draw the 3D map. The list shows every issue.</p></div>
  return <div ref={box} className={`ad-map3d${compact ? ' ad-map3d--compact' : ''}`} role="region" aria-label="3D map of reported issues. Taller columns are more severe." />
}

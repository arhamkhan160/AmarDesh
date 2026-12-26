import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { STYLE } from './mapStyle.js'

// Pick a spot by moving the map under a fixed pin: works the same by finger, mouse and arrow keys.
export default function PinMap({ start, onMove }) {
  const box = useRef(null)
  const move = useRef(onMove)
  move.current = onMove
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let m
    try {
      m = new maplibregl.Map({ container: box.current, style: STYLE, center: start ? [start.longitude, start.latitude] : [90.39, 23.8], zoom: start ? 16 : 11, attributionControl: { compact: true }, dragRotate: false, pitchWithRotate: false })
    } catch {
      setFailed(true)
      return
    }
    m.touchZoomRotate.disableRotation()
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    const from = m.getCenter()
    m.on('moveend', () => {
      const c = m.getCenter()
      if (c.distanceTo(from) > 1) move.current({ latitude: c.lat, longitude: c.lng }) // resizing also ends a "move"
    })
    return () => m.remove()
  }, [])
  if (failed) return <p className="ad-hint">This browser cannot draw the map. Use your location instead.</p>
  return (
    <div className="ad-pin">
      <div ref={box} className="ad-pin__map" role="region" aria-label="Move the map until the pin is on the spot" />
      <svg className="ad-pin__mark" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 23s8-7.4 8-13.6A8 8 0 0 0 4 9.4C4 15.6 12 23 12 23z" /><circle cx="12" cy="9.5" r="3" /></svg>
    </div>
  )
}

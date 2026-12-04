import { useEffect, useRef } from 'react'
import L from 'leaflet'

// Fix default marker icons in Vite
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const MODE_COLORS = {
  walk: '#64748b',
  metro: '#7b3f98',
  bus: '#ea580c',
  ride: '#0f766e',
}

export default function RouteMap({ origin, destination, selectedJourney }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerGroupRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current).setView([18.5204, 73.8567], 12)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map)
    mapRef.current = map
    layerGroupRef.current = L.layerGroup().addTo(map)

    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const group = layerGroupRef.current
    if (!map || !group) return
    group.clearLayers()

    const bounds = []

    if (origin) {
      L.circleMarker([origin.lat, origin.lon], {
        radius: 8,
        color: '#16a34a',
        fillColor: '#22c55e',
        fillOpacity: 0.9,
        weight: 2,
      })
        .bindPopup(`<b>From:</b> ${origin.name || 'Origin'}`)
        .addTo(group)
      bounds.push([origin.lat, origin.lon])
    }

    if (destination) {
      L.circleMarker([destination.lat, destination.lon], {
        radius: 8,
        color: '#dc2626',
        fillColor: '#ef4444',
        fillOpacity: 0.9,
        weight: 2,
      })
        .bindPopup(`<b>To:</b> ${destination.name || 'Destination'}`)
        .addTo(group)
      bounds.push([destination.lat, destination.lon])
    }

    if (selectedJourney?.legs) {
      selectedJourney.legs.forEach((leg) => {
        const pts = leg.geometry?.length ? leg.geometry : [[leg.from_lat, leg.from_lon], [leg.to_lat, leg.to_lon]]
        const color = leg.route_color || MODE_COLORS[leg.mode] || '#2563eb'
        L.polyline(pts, {
          color,
          weight: leg.mode === 'walk' ? 4 : 6,
          dashArray: leg.mode === 'walk' ? '6, 8' : undefined,
          opacity: 0.9,
        })
          .bindPopup(
            `<b>${leg.mode.toUpperCase()}</b> ${leg.route_short_name || ''}<br/>${leg.from_name} → ${leg.to_name}<br/>${leg.duration_min} min • ₹${Math.round(leg.fare_inr)}`
          )
          .addTo(group)
        pts.forEach((p) => bounds.push(p))
      })
    }

    if (bounds.length >= 2) {
      map.fitBounds(bounds, { padding: [36, 36] })
    } else if (bounds.length === 1) {
      map.setView(bounds[0], 14)
    }
  }, [origin, destination, selectedJourney])

  return (
    <div className="relative h-[360px] lg:h-[520px] w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-sm">
      <div ref={containerRef} className="h-full w-full" />
    </div>
  )
}

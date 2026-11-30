import { useEffect, useMemo, useRef } from 'react'
import L from 'leaflet'
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import { CATEGORY_CONFIG } from '../constants/categories'

function createPinIcon(color) {
  return L.divIcon({
    className: '',
    iconSize: [28, 36],
    iconAnchor: [14, 36],
    html: `<svg width="28" height="36" viewBox="0 0 28 36" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M14 0C6.268 0 0 6.268 0 14C0 24.5 14 36 14 36C14 36 28 24.5 28 14C28 6.268 21.732 0 14 0Z" fill="${color}" stroke="#ffffff" stroke-width="2"/>
      <circle cx="14" cy="14" r="5" fill="#ffffff"/>
    </svg>`,
  })
}

function MapViewportSync({ lat, lng }) {
  const map = useMap()
  useEffect(() => {
    map.panTo([lat, lng], { animate: true })
  }, [lat, lng, map])
  return null
}

function MapClickHandler({ onSelect }) {
  useMapEvents({
    click(e) {
      onSelect({
        lat: Number(e.latlng.lat.toFixed(6)),
        lng: Number(e.latlng.lng.toFixed(6)),
      })
    },
  })
  return null
}

export default function MapPicker({ lat, lng, category, onChange }) {
  const markerRef = useRef(null)
  const pinColor = CATEGORY_CONFIG[category]?.hex || '#4F46E5'
  const icon = useMemo(() => createPinIcon(pinColor), [pinColor])

  const eventHandlers = useMemo(
    () => ({
      dragend() {
        const marker = markerRef.current
        if (!marker) return
        const pos = marker.getLatLng()
        onChange({
          lat: Number(pos.lat.toFixed(6)),
          lng: Number(pos.lng.toFixed(6)),
        })
      },
    }),
    [onChange],
  )

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
      <MapContainer
        center={[lat, lng]}
        zoom={14}
        scrollWheelZoom={true}
        className="z-0 h-72 w-full sm:h-80"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapViewportSync lat={lat} lng={lng} />
        <MapClickHandler onSelect={onChange} />
        <Marker
          draggable
          position={[lat, lng]}
          icon={icon}
          ref={markerRef}
          eventHandlers={eventHandlers}
        />
      </MapContainer>
    </div>
  )
}

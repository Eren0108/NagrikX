import { useEffect } from 'react'
import { HeatLayer } from 'leaflet.heat'
import { useMap } from 'react-leaflet'

export default function HeatmapLayer({ points, enabled = true }) {
  const map = useMap()

  useEffect(() => {
    if (!enabled || !Array.isArray(points) || points.length === 0) {
      return undefined
    }

    const layer = new HeatLayer(points, {
      radius: 25,
      blur: 18,
      maxZoom: 17,
      max: 1.0,
    })
    layer.addTo(map)

    return () => {
      map.removeLayer(layer)
    }
  }, [map, points, enabled])

  return null
}

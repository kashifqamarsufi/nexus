export function validPoint(lat: number | null, lng: number | null): boolean {
  return lat !== null && lng !== null && Number.isFinite(lat) && Number.isFinite(lng)
    && Math.abs(lat) <= 90 && Math.abs(lng) <= 180
}

export function freshPing(ping: Date | null, now: number): boolean {
  if (!ping) return false
  const age = now - ping.getTime()
  return age >= 0 && age <= 300_000
}

export function distanceKm(lat1: number, lng1: number, lat2: number, lng2: number): number {
  const rad = Math.PI / 180
  const a = Math.sin((lat2-lat1)*rad/2)**2
    + Math.cos(lat1*rad)*Math.cos(lat2*rad)*Math.sin((lng2-lng1)*rad/2)**2
  return 6371 * 2 * Math.asin(Math.sqrt(Math.min(1, Math.max(0,a))))
}

// Degraded straight-line travel estimate at 30 km/h. Service delays are unknown.
export function travelMinutes(lat: number, lng: number, pickupLat: number, pickupLng: number, destLat: number, destLng: number): number {
  return Math.ceil((distanceKm(lat,lng,pickupLat,pickupLng) + distanceKm(pickupLat,pickupLng,destLat,destLng)) * 60 / 30)
}

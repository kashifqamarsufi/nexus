import { authorize } from '@/lib/api-access'
import { NextResponse } from 'next/server'
import { db } from '@/lib/db'

import { distanceKm, validPoint, freshPing, travelMinutes } from '@/lib/dispatch-geo'

// Calculate driver score for assignment
function calculateDriverScore(
  driver: {
    id: string
    driverCode: string
    name: string
    lat: number | null
    lng: number | null
    status: string
    performanceScore: number
    totalDeliveries: number
    rating: number
    vehicleType: string
  },
  order: {
    pickupWarehouseId: string
    customerLat: number | null
    customerLng: number | null
  },
  warehouse: { lat: number; lng: number }
): { score: number; breakdown: Record<string, number> } {
  let score = 0
  const breakdown: Record<string, number> = {}

  // Factor 1: Distance to pickup (weight: 35%)
  if (driver.lat !== null && driver.lng !== null) {
    const distanceToPickup = distanceKm(driver.lat, driver.lng, warehouse.lat, warehouse.lng)
    const distanceScore = Math.max(0, 100 - distanceToPickup * 5)
    breakdown.distance = distanceScore * 0.35
    score += breakdown.distance
  } else {
    breakdown.distance = 0
  }

  // Factor 2: Driver performance score (weight: 25%)
  breakdown.performance = driver.performanceScore * 0.25
  score += breakdown.performance

  // Factor 3: Driver rating (weight: 20%)
  breakdown.rating = driver.rating * 20 * 0.2
  score += breakdown.rating

  // Factor 4: Vehicle type suitability (weight: 10%)
  const vehicleBonus = driver.vehicleType === 'motorcycle' ? 100 : driver.vehicleType === 'car' ? 80 : 60
  breakdown.vehicle = vehicleBonus * 0.1
  score += breakdown.vehicle

  // Factor 5: Experience (weight: 10%)
  const experienceScore = Math.min(100, driver.totalDeliveries / 10)
  breakdown.experience = experienceScore * 0.1
  score += breakdown.experience

  return { score: Math.round(score * 100) / 100, breakdown }
}

class Conflict extends Error {}

export async function POST(request: Request) {
  const denied = authorize(request)
  if (denied) return denied
  const body = await request.json().catch(() => null)
  if (typeof body?.orderId !== 'string' || !body.orderId || (body.driverId != null && typeof body.driverId !== 'string')) {
    return NextResponse.json({error: 'Invalid order or driver identifier'}, {status: 400})
  }
  const {orderId, driverId} = body
  try {
    const result = await db.$transaction(async tx => {
      const include = {driver: true, pickupWarehouse: true} as const
      const order = await tx.order.findUnique({where: {id: orderId}, include})
      if (!order) return null
      if (order.status === 'assigned' && order.driverId && (!driverId || driverId === order.driverId)) {
        return {success: true, order, replayed: true}
      }
      if (order.status !== 'pending' || order.driverId) throw new Conflict('Order is no longer pending')
      const warehouse = order.pickupWarehouse
      if (!warehouse.isActive || !validPoint(warehouse.lat, warehouse.lng) || !validPoint(order.customerLat, order.customerLng)) {
        throw new Conflict('Pickup or delivery location unavailable')
      }
      const now = new Date()
      const available = await tx.driver.findMany({where: {id: driverId ?? undefined, status: 'idle', isActive: true}})
      const ranked = available.filter(d => validPoint(d.lat,d.lng) && freshPing(d.lastPingAt,now.getTime()))
        .map(driver => ({driver, ...calculateDriverScore(driver,order,warehouse)}))
        .sort((a,b) => b.score-a.score || a.driver.id.localeCompare(b.driver.id))
      const best = ranked[0]
      if (!best) throw new Conflict('No eligible driver')
      const driver = best.driver
      const reserved = await tx.driver.updateMany({
        where: {id: driver.id, status: 'idle', isActive: true, lastPingAt: driver.lastPingAt},
        data: {status: 'at_pickup'},
      })
      if (reserved.count !== 1) throw new Conflict('Driver reservation conflict')
      const minutes = travelMinutes(driver.lat!,driver.lng!,warehouse.lat,warehouse.lng,order.customerLat!,order.customerLng!)
      const assigned = await tx.order.updateMany({
        where: {id: orderId, status: 'pending', driverId: null},
        data: {driverId: driver.id, status: 'assigned', assignedAt: now, baseEtaMinutes: minutes, mlEtaMinutes: null},
      })
      if (assigned.count !== 1) throw new Conflict('Order reservation conflict')
      return {
        success: true, order: await tx.order.findUniqueOrThrow({where: {id: orderId}, include}),
        assignment: {id: orderId, driverCode: driver.driverCode, driverName: driver.name,
          warehouseId: warehouse.id, warehouseName: warehouse.name, score: best.score, breakdown: best.breakdown,
          baseEta: minutes, mlEta: null, etaSource: 'straight_line_30_kmh', isBatched: false, timestamp: now.toISOString()},
      }
    })
    return result ? NextResponse.json(result) : NextResponse.json({error:'Order not found'},{status:404})
  } catch (error) {
    if (error instanceof Conflict) return NextResponse.json({error:error.message},{status:409})
    return NextResponse.json({error:'Assignment temporarily unavailable'},{status:503})
  }
}

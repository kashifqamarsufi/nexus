import { z } from 'zod'

const id = z.string().min(1)
const timestamp = z.iso.datetime({ offset: true })
const count = z.int().nonnegative()
const lat = z.number().min(-90).max(90)
const lng = z.number().min(-180).max(180)
const orderStatus = z.enum(['pending', 'offered', 'assigned', 'picked_up', 'delivered', 'failed', 'cancelled'])
const driver = z.object({
  id, driverCode: id, name: z.string(), vehicleType: z.string(), isActive: z.boolean(),
  status: z.enum(['offline', 'idle', 'at_pickup', 'delivering']), lat: lat.nullable(), lng: lng.nullable(),
  speed: z.number().nullable(), heading: z.number().nullable(), lastPingAt: timestamp.nullable(),
  totalDeliveries: count, successfulDeliveries: count, homeWarehouseId: id.nullable(),
  performanceScore:z.number(), rating:z.number(),
})
const order = z.object({
  id, orderCode: id, vendorName: z.string(), customerAddress: z.string(), pickupWarehouseId: id,
  driverId: id.nullable(), status: orderStatus, priority: z.string(), customerLat: lat.nullable(),
  customerLng: lng.nullable(), baseEtaMinutes: count.nullable(), createdAt: timestamp, updatedAt: timestamp,
})
const warehouse = z.object({ id, name: z.string(), city: z.string().nullable(), lat, lng, isActive: z.boolean(), queueDepth: count })
const alert = z.object({
  id, type: id, severity: z.enum(['critical','high','medium','low']), message: z.string(),
  recommendedAction: z.string().nullable(), orderId: id.nullable(), driverId: id.nullable(),
  isResolved: z.boolean(), createdAt: timestamp,
})
const kpis = z.object({
  dailyLoad: count, fleetSuccessRate: z.number().min(0).max(100).nullable(), missedRevenue: z.number().nullable(),
  activeDrivers: count, totalDrivers: count, activeOrders: count, pendingOrders: count,
  successfulToday: count, unresolvedAlerts: count,
})
const event = z.object({
  cursor: count, event_id: z.uuid(), schema_version: z.literal(1), operator_id: id, entity_type: id,
  entity_id: id, version: count, kind: id, actor: id, source: id, occurred_at: timestamp,
  received_at: timestamp, trace_id: z.uuid(), payload: z.record(z.string(), z.unknown()),
})
export const reads = { drivers: driver.array(), orders: order.array(), warehouses: warehouse.array(),
  alerts: alert.array(), kpis, events: event.array() }
export const newOrder = z.object({ orderCode: id, vendorName: id, customerAddress: id, pickupWarehouseId: id,
  customerLat: lat, customerLng: lng, priority: z.string().optional() })
const assignment = z.object({ id: z.uuid(), driverId: id, driverCode: id, driverName: z.string(),
  warehouseId: id, warehouseName: z.string(), baseEta: count, mlEta: count.nullable(), etaSource: id,
  isBatched: z.boolean(), timestamp, score:z.number(), breakdown:z.record(z.string(),z.number()) })
export const writes = {
  orders: [newOrder, z.object({ id, orderCode: id, status: z.literal('pending') })],
  'orders/{id}/dispatch': [z.object({driverId: id.nullable().optional()}),
    z.object({ success: z.literal(true), orderId: id, status: z.literal('offered'), assignment })],
  'orders/{id}/events': [z.object({action: z.enum(['accept','reject','expire','pickup','complete','cancel','fail'])}),
    z.object({orderId: id, status: orderStatus, action: id})],
  'drivers/{id}/telemetry': [z.object({lng, lat, speed: z.number().min(0).max(300),
    heading: z.number().min(0).max(360), occurredAt: timestamp}), z.object({eventId: z.uuid(), applied: z.boolean()})],
  'alerts/{id}/resolve': [null, z.object({id, isResolved: z.literal(true)})],
} as const

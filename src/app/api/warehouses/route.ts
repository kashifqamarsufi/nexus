import { authorize } from '@/lib/api-access'
import { NextResponse } from 'next/server'
import { db } from '@/lib/db'

export async function GET(request: Request) {
  const denied = authorize(request)
  if (denied) return denied
  try {
    const warehouses = await db.warehouse.findMany({
      include: {
        _count: {
          select: { drivers: true, orders: true },
        },
      },
    })
    const pending = await db.order.groupBy({
      by: ['pickupWarehouseId'],
      where: { status: 'pending' },
      _count: { _all: true },
    })
    const counts = new Map(pending.map(group => [group.pickupWarehouseId, group._count._all]))
    return NextResponse.json(warehouses.map(warehouse => ({
      ...warehouse, queueDepth: counts.get(warehouse.id) ?? 0,
    })))
  } catch (error) {
    console.error('Error fetching warehouses:', error)
    return NextResponse.json({ error: 'Failed to fetch warehouses' }, { status: 500 })
  }
}

'use client'
import { useNexusStore } from '@/lib/nexus-store'

export function WarehouseLoadMonitor() {
  const warehouses = useNexusStore(state => state.warehouses)
  return <section className="rounded-xl bg-slate-800 p-4">
    <h3>Warehouse queue depth</h3>
    {warehouses.length === 0 && <p>No warehouse records available.</p>}
    <ul>{warehouses.map(w => <li key={w.id}>{w.name}: {w.queueDepth} queued orders</li>)}</ul>
  </section>
}

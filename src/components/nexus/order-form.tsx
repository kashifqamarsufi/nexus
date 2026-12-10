'use client'

import { useRef, useState, type FormEvent } from 'react'
import type { Warehouse } from '@/lib/nexus-store'
import { newOrder, writes } from '@/lib/operational-contract'

interface Props {
  warehouses: Warehouse[]
  onClose: () => void
  onCreated: () => Promise<void>
}

export function OrderForm({ warehouses, onClose, onCreated }: Props) {
  const last = useRef<{body: string; key: string} | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const fields = Object.fromEntries(new FormData(event.currentTarget))
    const result = newOrder.safeParse({...fields, customerLat: Number(fields.customerLat), customerLng: Number(fields.customerLng)})
    if (!result.success) { setError('Check the order details and coordinates.'); return }
    const body = JSON.stringify(result.data)
    if (last.current?.body !== body) last.current = {body, key: crypto.randomUUID()}
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/v1/orders', { method: 'POST', body,
        headers: {'Content-Type': 'application/json', 'Idempotency-Key': last.current.key} })
      if (!response.ok) throw new Error('Order unavailable')
      writes.orders[1].parse(await response.json())
      await onCreated()
    } catch {
      setError('Could not confirm the order. Retry with the same details to check its status.')
    } finally { setBusy(false) }
  }
  return <form aria-label="New delivery order" onSubmit={submit} className="relative z-50 mx-auto grid max-w-md gap-3 rounded bg-slate-800 p-4 text-white">
    <h2>New delivery order</h2>
    {([['orderCode','Order code'],['vendorName','Vendor'],['customerAddress','Delivery address']] as const)
      .map(([name,label]) => <label key={name}>{label}<input required name={name} className="block w-full bg-slate-700" /></label>)}
    <label>Pickup warehouse<select required name="pickupWarehouseId" className="block w-full bg-slate-700">
      {warehouses.filter(w => w.isActive).map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
    </select></label>
    <label>Latitude<input required type="number" step="any" min="-90" max="90" name="customerLat" className="block w-full bg-slate-700" /></label>
    <label>Longitude<input required type="number" step="any" min="-180" max="180" name="customerLng" className="block w-full bg-slate-700" /></label>
    {error && <p role="alert">{error}</p>}
    <button disabled={busy} type="submit">Save order</button>
    <button disabled={busy} type="button" onClick={onClose}>Cancel</button>
  </form>
}

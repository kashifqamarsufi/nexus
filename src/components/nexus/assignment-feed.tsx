'use client'
import { useNexusStore } from '@/lib/nexus-store'

export function AssignmentFeed() {
  const assignments = useNexusStore(state => state.assignments)
  return <section className="h-full overflow-auto rounded-xl bg-slate-800 p-4">
    <h3>Dispatch decisions this session</h3>
    {assignments.length === 0 && <p>No recorded assignments.</p>}
    <ol>{assignments.map(item => <li key={item.id} className="py-2">
      {item.driverCode} · {item.warehouseName} · Estimated travel {item.baseEta} min
    </li>)}</ol>
  </section>
}

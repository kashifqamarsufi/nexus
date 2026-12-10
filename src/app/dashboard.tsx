'use client'

import { useEffect, useState, useCallback } from 'react'
import dynamic from 'next/dynamic'
import { Sidebar } from '@/components/nexus/sidebar'
import { KPICards } from '@/components/nexus/kpi-cards'
import { AssignmentFeed } from '@/components/nexus/assignment-feed'
import { WarehouseLoadMonitor } from '@/components/nexus/warehouse-load-monitor'
import { DriverFleetTable } from '@/components/nexus/driver-fleet-table'
import { AlertsPanel } from '@/components/nexus/alerts-panel'
import { HeatmapView } from '@/components/nexus/heatmap-view'
import { ControlPanel } from '@/components/nexus/control-panel'
import { OrderForm } from '@/components/nexus/order-form'
import { reads, writes } from '@/lib/operational-contract'
import { useNexusStore } from '@/lib/nexus-store'

// Dynamically import the map to avoid SSR issues with Leaflet
const LiveMap = dynamic(
  () => import('@/components/nexus/live-map').then((mod) => mod.LiveMap),
  {
    ssr: false,
    loading: () => (
      <div className="h-full bg-slate-800 rounded-xl flex items-center justify-center">
        <div className="text-slate-400">Loading map...</div>
      </div>
    ),
  }
)

export default function NexusDashboard({ operational }: { operational: boolean }) {
  const api = operational ? '/api/v1' : '/api'
  const {
    sidebarTab,
    setDrivers,
    setOrders,
    setWarehouses,
    setAlerts,
    setKPIs,
    addAssignment,
    warehouses,
    orders,
  } = useNexusStore()
  const [isSimulating, setIsSimulating] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState(false)
  const [creating, setCreating] = useState(false)
  const [actionError, setActionError] = useState('')

  // Fetch initial data
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [driversRes, ordersRes, warehousesRes, alertsRes, kpisRes] = await Promise.all([
          fetch(api + '/drivers'),
          fetch(api + '/orders'),
          fetch(api + '/warehouses'),
          fetch(api + '/alerts'),
          fetch(api + '/kpis'),
        ])

        if (![driversRes, ordersRes, warehousesRes, alertsRes, kpisRes].every(response => response.ok)) throw new Error('Dashboard unavailable')
        const [driversData, ordersData, warehousesData, alertsData, kpisData] = await Promise.all([
          driversRes.json(),
          ordersRes.json(),
          warehousesRes.json(),
          alertsRes.json(),
          kpisRes.json(),
        ])

        if (![driversData, ordersData, warehousesData, alertsData].every(Array.isArray) || !kpisData || typeof kpisData.dailyLoad !== 'number') throw new Error('Invalid dashboard response')
        if (operational) {
          reads.drivers.parse(driversData)
          reads.orders.parse(ordersData)
          reads.warehouses.parse(warehousesData)
          reads.alerts.parse(alertsData)
          reads.kpis.parse(kpisData)
        }
        if (driversRes.ok && Array.isArray(driversData)) setDrivers(driversData)
        if (ordersRes.ok && Array.isArray(ordersData)) setOrders(ordersData)
        setWarehouses(warehousesData)
        setAlerts(alertsData)
        if (kpisRes.ok && typeof kpisData?.dailyLoad === "number") setKPIs(kpisData)
        setIsLoading(false)
      } catch (error) {
        setLoadError(true)
        console.error('Failed to fetch initial data:', error)
        setIsLoading(false)
      }
    }

    fetchData()
  }, [api, operational, setDrivers, setOrders, setWarehouses, setAlerts, setKPIs])

  // Simulation loop
  useEffect(() => {
    if (!isSimulating) return

    const interval = setInterval(async () => {
      try {
        // Update driver positions
        await fetch('/api/simulate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'update_positions' }),
        })

        // Refresh drivers
        const res = await fetch(api + '/drivers')
        const data = await res.json()
        if (res.ok && Array.isArray(data)) setDrivers(data)
      } catch (error) {
        console.error('Simulation error:', error)
      }
    }, 3000)

    return () => clearInterval(interval)
  }, [api, isSimulating, setDrivers])

  // Refresh data periodically
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const kpisRes = await fetch(api + '/kpis')
        const kpisData = await kpisRes.json()
        if (kpisRes.ok && typeof kpisData?.dailyLoad === "number") setKPIs(kpisData)
      } catch (error) {
        console.error('Failed to refresh KPIs:', error)
      }
    }, 10000)

    return () => clearInterval(interval)
  }, [api, setKPIs])

  // Handle order creation
  const handleCreateOrder = useCallback(async () => {
    try {
      const res = await fetch('/api/simulate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'create_order' }),
      })
      const data = await res.json()

      if (data.success) {
        // Refresh orders
        const ordersRes = await fetch(api + '/orders')
        const ordersData = await ordersRes.json()
        if (ordersRes.ok && Array.isArray(ordersData)) setOrders(ordersData)
      }
    } catch (error) {
      console.error('Failed to create order:', error)
    }
  }, [api, setOrders])

  // Handle auto-assign
  const handleAutoAssign = useCallback(async () => {
    setActionError('')
    try {
      const pendingOrders = orders.filter((o) => o.status === 'pending')

      for (const order of pendingOrders.slice(0, 3)) {
        const res = await fetch(operational ? api + '/orders/' + encodeURIComponent(order.id) + '/dispatch' : '/api/assign', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Idempotency-Key': crypto.randomUUID() },
          body: JSON.stringify(operational ? {} : { orderId: order.id }),
        })
        const data = await res.json()
        if (!res.ok) {
          setActionError(data.error ?? 'Assignment unavailable')
          continue
        }
        if (operational) writes['orders/{id}/dispatch'][1].parse(data)

        if (data.success && data.assignment) {
          addAssignment(data.assignment)
        }
      }

      // Refresh data
      const [ordersRes, driversRes] = await Promise.all([
        fetch(api + '/orders'),
        fetch(api + '/drivers'),
      ])
      const [ordersData, driversData] = await Promise.all([
        ordersRes.json(),
        driversRes.json(),
      ])
      if (ordersRes.ok && Array.isArray(ordersData)) setOrders(ordersData)
      if (driversRes.ok && Array.isArray(driversData)) setDrivers(driversData)
    } catch (error) {
      setActionError('Assignment unavailable. Refresh to check the order status.')
      console.error('Auto-assign error:', error)
    }
  }, [api, operational, orders, addAssignment, setOrders, setDrivers])

  if (loadError) return <main role="alert" className="p-6">Dashboard unavailable. <button onClick={() => window.location.reload()}>Retry</button></main>

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 mx-auto mb-4 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-slate-400">Loading NEXUS Dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Sidebar */}
      <Sidebar />

      {/* Main content */}
      <main className="lg:ml-64 min-w-0 min-h-screen">
        {/* Control panel */}
        <ControlPanel
          onSimulateOrder={operational ? () => setCreating(true) : handleCreateOrder}
          operational={operational}
          onUpdatePositions={handleAutoAssign}
          isSimulating={isSimulating}
          setIsSimulating={setIsSimulating}
        />
        {actionError && <p role="alert" className="p-4 text-amber-300">{actionError}</p>}
        {creating && <OrderForm warehouses={warehouses} onClose={() => setCreating(false)}
          onCreated={async () => {
            const response = await fetch(api + '/orders')
            if (!response.ok) throw new Error('Order list unavailable')
            setOrders(reads.orders.parse(await response.json()))
            setCreating(false)
          }} />}

        {/* Content based on selected tab */}
        {sidebarTab === 'dashboard' && (
          <div className="p-4 pt-20">
            {/* KPI Cards */}
            <KPICards />

            {/* Main grid */}
            <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 mt-4">
              {/* Map - takes 2 columns */}
              <div className="xl:col-span-2 min-w-0 h-[500px]">
                <LiveMap operational={operational} />
              </div>

              {/* Assignment feed */}
              <div className="h-[500px]">
                <AssignmentFeed />
              </div>
            </div>

            {/* Warehouse load monitor */}
            <div className="mt-4">
              <WarehouseLoadMonitor />
            </div>
          </div>
        )}

        {sidebarTab === 'map' && (
          <div className="p-4 pt-20 h-screen">
            <div className="h-[calc(100vh-120px)]">
              <LiveMap operational={operational} />
            </div>
          </div>
        )}

        {sidebarTab === 'drivers' && (
          <div className="p-4 pt-20 h-screen">
            <div className="h-[calc(100vh-120px)]">
              <DriverFleetTable api={api} />
            </div>
          </div>
        )}

        {sidebarTab === 'heatmaps' && (
          <div className="p-4 pt-20 h-screen">
            <div className="h-[calc(100vh-120px)]">
              {operational ? <p>Demand forecasts unavailable</p> : <HeatmapView />}
            </div>
          </div>
        )}

        {sidebarTab === 'alerts' && (
          <div className="p-4 pt-20 h-screen">
            <div className="h-[calc(100vh-120px)]">
              <AlertsPanel api={api} />
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

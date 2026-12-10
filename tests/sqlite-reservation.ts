import assert from 'node:assert/strict'
import { mkdtempSync, closeSync, openSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

process.env.NEXUS_LEGACY_FIXTURE = '1'
if (process.argv[2] === 'assign') {
  const { POST } = await import('../src/app/api/assign/route')
  const response = await POST(new Request('http://localhost/api/assign', {
    method: 'POST', headers: {authorization:'Basic '+Buffer.from('operator:'+process.env.NEXUS_OPERATOR_PASSWORD).toString('base64')}, body: JSON.stringify({ orderId: process.argv[3], driverId: process.argv[4] }),
  }))
  console.log(JSON.stringify({http: response.status, body: await response.json()}))
} else {
  process.env.NEXUS_OPERATOR_PASSWORD = crypto.randomUUID()
  const dir = mkdtempSync(join(tmpdir(),'nexus-reservation-'))
  const dbFile = join(dir,'test.db')
  closeSync(openSync(dbFile,'wx'))
  process.env.DATABASE_URL = 'file:' + dbFile.replaceAll('\\','/')
  const sync = Bun.spawnSync(['node','node_modules/prisma/build/index.js','db','push','--skip-generate'], {env:{...process.env,DATABASE_URL:process.env.DATABASE_URL}})
  assert.equal(sync.exitCode,0,sync.stderr.toString())
  const { PrismaClient } = await import('@prisma/client')
  const db = new PrismaClient()
  async function assign(id: string, driverId?: string) {
    const proc = Bun.spawn([process.execPath,import.meta.path,'assign',id,...(driverId ? [driverId] : [])],{stdout:'pipe',env:{...process.env,DATABASE_URL:process.env.DATABASE_URL}})
    const output = await new Response(proc.stdout).text()
    assert.equal(await proc.exited,0)
    return JSON.parse(output.trim().split('\n').at(-1)!)
  }
  try {
    await db.warehouse.create({data:{id:'w',name:'Fixture',lat:0,lng:0}})
    const driver=await db.driver.create({data:{driverCode:'d',name:'Fixture',lat:0,lng:0,status:'idle',lastPingAt:new Date()}})
    const order = (id:string) => db.order.create({data:{id,orderCode:id,vendorName:'Fixture',customerAddress:'Fixture',customerLat:0,customerLng:1,pickupWarehouseId:'w'}})
    await order('a')
    await order('b')
    const auth = { authorization: 'Basic ' + Buffer.from('operator:' + process.env.NEXUS_OPERATOR_PASSWORD).toString('base64') }
    const { POST: createOrder } = await import('../src/app/api/orders/route')
    for (const coords of [{ customerLat: 91, customerLng: 0 }, { customerLat: 0 }]) {
      const response = await createOrder(new Request('http://localhost/api/orders', {
        method: 'POST', headers: auth, body: JSON.stringify(coords),
      }))
      assert.equal(response.status, 400)
    }
    const { GET: warehouses } = await import('../src/app/api/warehouses/route')
    async function queueDepth() {
      const response = await warehouses(new Request('http://localhost/api/warehouses', { headers: auth }))
      assert.equal(response.status, 200)
      return (await response.json())[0].queueDepth
    }
    assert.equal(await queueDepth(), 2)
    await db.driver.update({ where: { id: driver.id }, data: { lastPingAt: new Date(0) } })
    assert.equal((await assign('a', driver.id)).http, 409)
    await db.driver.update({ where: { id: driver.id }, data: { lastPingAt: new Date(), isActive: false } })
    assert.equal((await assign('a', driver.id)).http, 409)
    await db.driver.update({ where: { id: driver.id }, data: { isActive: true } })
    assert.equal((await assign('a', 'unknown')).http, 409)
    const responses=await Promise.all([assign('a', driver.id),assign('b')])
    assert.equal(responses.filter(r=>r.body.success).length,1)
    const winner=await db.order.findFirstOrThrow({where:{driverId:driver.id}})
    assert.equal(await db.order.count({where:{driverId:driver.id}}),1)
    assert.equal(await queueDepth(), 1)
    assert.equal(winner.baseEtaMinutes,223)
    assert.equal((await assign(winner.id)).body.replayed,true)
    const { POST: complete } = await import('../src/app/api/simulate/route')
    const finish = (orderId: string) => complete(new Request('http://localhost/api/simulate', {
      method: 'POST',
      headers: { authorization: 'Basic ' + Buffer.from('operator:' + process.env.NEXUS_OPERATOR_PASSWORD).toString('base64') },
      body: JSON.stringify({ action: 'complete_delivery', orderId }),
    }))
    assert.equal((await finish(winner.id === 'a' ? 'b' : 'a')).status, 409)
    assert.equal((await (await finish(winner.id)).json()).replayed, false)
    assert.equal((await (await finish(winner.id)).json()).replayed, true)
    const released = await db.driver.findUniqueOrThrow({ where: { id: driver.id } })
    assert.equal(released.status, 'idle')
    assert.equal(released.totalDeliveries, 1)
    assert.equal(released.successfulDeliveries, 1)
    assert.equal((await assign(winner.id)).http,409)
    await db.$executeRawUnsafe("CREATE TRIGGER fail_order BEFORE UPDATE ON orders BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    const loser=winner.id==='a'?'b':'a'
    assert.equal((await assign(loser)).body.success,undefined)
    assert.equal((await db.driver.findUniqueOrThrow({where:{id:driver.id}})).status,'idle')
    assert.equal((await db.order.findUniqueOrThrow({where:{id:loser}})).status,'pending')
    console.log('PASS SQLite reservation, replay, terminal state and rollback')
  } finally {await db.$disconnect()}
}

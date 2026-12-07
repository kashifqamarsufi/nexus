import assert from 'node:assert/strict'
import { mkdtempSync, closeSync, openSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

if (process.argv[2] === 'assign') {
  const { POST } = await import('../src/app/api/assign/route')
  const response = await POST(new Request('http://localhost/api/assign', {
    method: 'POST', body: JSON.stringify({ orderId: process.argv[3] }),
  }))
  console.log(JSON.stringify({http: response.status, body: await response.json()}))
} else {
  const dir = mkdtempSync(join(tmpdir(),'nexus-reservation-'))
  const dbFile = join(dir,'test.db')
  closeSync(openSync(dbFile,'wx'))
  process.env.DATABASE_URL = 'file:' + dbFile.replaceAll('\\','/')
  const sync = Bun.spawnSync(['node','node_modules/prisma/build/index.js','db','push','--skip-generate'], {env:{...process.env,DATABASE_URL:process.env.DATABASE_URL}})
  assert.equal(sync.exitCode,0,sync.stderr.toString())
  const { PrismaClient } = await import('@prisma/client')
  const db = new PrismaClient()
  async function assign(id: string) {
    const proc = Bun.spawn([process.execPath,import.meta.path,'assign',id],{stdout:'pipe',env:{...process.env,DATABASE_URL:process.env.DATABASE_URL}})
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
    const responses=await Promise.all([assign('a'),assign('b')])
    assert.equal(responses.filter(r=>r.body.success).length,1)
    const winner=await db.order.findFirstOrThrow({where:{driverId:driver.id}})
    assert.equal(await db.order.count({where:{driverId:driver.id}}),1)
    assert.equal(winner.baseEtaMinutes,223)
    assert.equal((await assign(winner.id)).body.replayed,true)
    await db.order.update({where:{id:winner.id},data:{status:'delivered'}})
    assert.equal((await assign(winner.id)).http,409)
    await db.driver.update({where:{id:driver.id},data:{status:'idle'}})
    await db.$executeRawUnsafe("CREATE TRIGGER fail_order BEFORE UPDATE ON orders BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    const loser=winner.id==='a'?'b':'a'
    assert.equal((await assign(loser)).body.success,undefined)
    assert.equal((await db.driver.findUniqueOrThrow({where:{id:driver.id}})).status,'idle')
    assert.equal((await db.order.findUniqueOrThrow({where:{id:loser}})).status,'pending')
    console.log('PASS SQLite reservation, replay, terminal state and rollback')
  } finally {await db.$disconnect()}
}

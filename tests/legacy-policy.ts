import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { execFileSync } from 'node:child_process'

const scratch = await mkdtemp(join(tmpdir(),'nexus-policy-'))
const database = join(scratch,'policy.db')
const output = process.argv[2]
if (!output) throw new Error('Expected a new parity result path')
process.env.DATABASE_URL='file:'+database.replaceAll('\\','/')
process.env.NEXUS_LEGACY_FIXTURE='1'
delete process.env.NEXUS_API_PORT
process.env.NEXUS_OPERATOR_PASSWORD=randomUUID()
const {db} = await import('../src/lib/db')
const {POST} = await import('../src/app/api/assign/route')
const cases=JSON.parse(await readFile(new URL('./assignment-parity.json',import.meta.url),'utf8'))
const decisions: Record<string,unknown>={}
try {
  await writeFile(database,'',{flag:'wx'})
  execFileSync('node',['node_modules/prisma/build/index.js','db','push','--skip-generate'],
    {stdio:'inherit',env:{...process.env,DATABASE_URL:process.env.DATABASE_URL}})
  for (const scenario of cases) {
    await db.order.deleteMany()
    await db.driver.deleteMany()
    await db.warehouse.deleteMany()
    await db.warehouse.create({data:{id:'w',name:'Fixture',lat:0,lng:0,isActive:scenario.warehouseActive??true}})
    for (const row of scenario.drivers) await db.driver.create({data:{id:row.id,driverCode:row.id,name:row.id,
      lat:row.lng===null?null:0,lng:row.lng,performanceScore:row.performance??75,rating:row.rating??4.5,
      vehicleType:'motorcycle',status:row.status??'idle',isActive:row.active??true,
      lastPingAt:new Date(Date.now()-(row.age??5)*1000)}})
    const destination='destination' in scenario?scenario.destination:1
    await db.order.create({data:{id:'o',orderCode:'o',vendorName:'Fixture',customerAddress:'Fixture',
      pickupWarehouseId:'w',customerLat:destination===null?null:0,customerLng:destination}})
    const response=await POST(new Request('http://localhost/api/assign',{method:'POST',
      headers:{authorization:'Basic '+Buffer.from('operator:'+process.env.NEXUS_OPERATOR_PASSWORD).toString('base64')},
      body:JSON.stringify({orderId:'o',driverId:scenario.manual})}))
    assert.equal(response.status,scenario.expected===null?409:200,scenario.case)
    const {assignment}=await response.json()
    const expectedDriver=scenario.legacyLocaleTie
      ? scenario.drivers.map((d:{id:string})=>d.id).sort((a:string,b:string)=>a.localeCompare(b))[0]
      : scenario.expected
    assert.equal(assignment?.driverCode??null,expectedDriver)
    if(scenario.case==='midpoint-even') assert.equal(assignment.score,75.13)
    decisions[scenario.case]=assignment?{driver:assignment.driverCode,score:assignment.score,
      breakdown:assignment.breakdown,eta:assignment.baseEta}:null
  }
  await writeFile(output,JSON.stringify(decisions),{flag:'wx'})
} finally {
  await db.$disconnect()
  await rm(scratch,{recursive:true,force:true})
}

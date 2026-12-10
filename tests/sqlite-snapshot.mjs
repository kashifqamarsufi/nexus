import { execFileSync } from 'node:child_process'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { PrismaClient } from '@prisma/client'

const output = process.argv[2]
if (!output) throw new Error('Expected a new snapshot file path')
const scratch = await mkdtemp(join(tmpdir(), 'nexus-import-'))
const database = join(scratch, 'fixture.db')
const url = 'file:' + database.replaceAll('\\', '/')
const client = new PrismaClient({datasourceUrl: url})
try {
  await writeFile(database, '', {flag: 'wx'})
  execFileSync(process.execPath, ['node_modules/prisma/build/index.js','db','push','--skip-generate'],
    {env:{...process.env, DATABASE_URL:url}, stdio:'inherit'})
  await client.$transaction(async tx => {
    await tx.warehouse.create({data:{id:'w',name:'Fixture',lat:0,lng:0}})
    await tx.driver.create({data:{id:'d',driverCode:'d',name:'Fixture',vehicleType:'bike',status:'idle',lat:0,lng:0}})
    for (const id of ['a','b']) await tx.order.create({data:{id,orderCode:id,vendorName:'Fixture',
      customerAddress:'Test address',pickupWarehouseId:'w',customerLat:0,customerLng:1}})
    await tx.order.create({data:{id:'history',orderCode:'history',vendorName:'Fixture',customerAddress:'Test address',
      pickupWarehouseId:'w',driverId:'d',customerLat:-12.5,customerLng:44.25,status:'delivered',
      actualDeliveryAt:new Date('2025-01-02T03:04:05Z'),createdAt:new Date('2025-01-02T02:00:00Z')}})
  })
  execFileSync(process.env.PYTHON || 'python', ['scripts/export-legacy-sqlite.py',database,output,'--operator','fixture'],{stdio:'inherit'})
} finally {
  await client.$disconnect()
  await rm(scratch,{recursive:true,force:true})
}

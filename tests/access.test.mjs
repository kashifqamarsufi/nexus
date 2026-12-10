import test from 'node:test'
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { authorize } from '../src/lib/api-access.ts'

test('single-operator database access is closed by default and role limited', () => {
  const secret = randomUUID()
  const make = (method, role, cross=false, scheme='Basic') => new Request('http://localhost/api/orders', {method,headers:{
    authorization:scheme+' '+Buffer.from(role+':'+secret).toString('base64'),
    'sec-fetch-site':cross?'cross-site':'same-origin'
  }})
  delete process.env.NEXUS_OPERATOR_PASSWORD
  delete process.env.NEXUS_READER_PASSWORD
  delete process.env.NEXUS_LEGACY_FIXTURE
  assert.equal(authorize(make('GET','operator'))?.status,410)
  process.env.NEXUS_LEGACY_FIXTURE='1'
  process.env.DATABASE_URL='file:./fixture.db'
  assert.equal(authorize(make('GET','operator'))?.status,401)
  process.env.NEXUS_READER_PASSWORD=secret
  assert.equal(authorize(make('GET','reader')),null)
  assert.equal(authorize(make('GET','reader',false,'bAsIc')),null)
  assert.equal(authorize(make('GET','reader',false,'Bearer'))?.status,401)
  assert.equal(authorize(make('POST','reader'))?.status,403)
  process.env.NEXUS_OPERATOR_PASSWORD=secret
  assert.equal(authorize(make('POST','operator')),null)
  assert.equal(authorize(make('POST','operator',true))?.status,403)
})

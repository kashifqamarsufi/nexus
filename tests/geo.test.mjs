import test from 'node:test'
import assert from 'node:assert/strict'
import { validPoint, freshPing, travelMinutes } from '../src/lib/dispatch-geo.ts'

test('coordinates accept both zero axes and reject invalid observations', () => {
  assert.ok(validPoint(0, 0))
  for (const [lat, lng] of [[null,0],[0,null],[91,0],[0,-181],[Infinity,0],[NaN,0]]) assert.equal(validPoint(lat,lng),false)
})
test('ETA accounts for both route legs in minutes', () => {
  assert.equal(travelMinutes(0,0,0,0,0,0),0)
  assert.equal(travelMinutes(0,0,0,1,0,2),445)
  assert.ok(travelMinutes(0,-1,0,1,0,2)>travelMinutes(0,0,0,1,0,2))
})
test('telemetry freshness rejects unknown, stale and future fixes', () => {
  const now=600_000
  assert.ok(freshPing(new Date(now-60_000),now))
  for(const fix of [null,new Date(0),new Date(now+1)]) assert.equal(freshPing(fix,now),false)
})

import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

test('proxy upstream is fixed to the local dashboard', () => {
  const config = readFileSync(new URL('../Caddyfile', import.meta.url), 'utf8')
  const upstreams = [...config.matchAll(/^\s*reverse_proxy\s+(\S+)/gm)].map(match => match[1])
  assert.deepEqual(upstreams, ['127.0.0.1:3000'])
})

import assert from 'node:assert/strict'
import { spawn, spawnSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { once } from 'node:events'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { createServer } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'

const directory = await mkdtemp(join(tmpdir(), 'nexus-http-'))
const database = join(directory, 'db.sqlite')
let server
try {
  await writeFile(database, '', { flag: 'wx' })
  const socket = createServer()
  socket.listen(0, '127.0.0.1')
  await once(socket, 'listening')
  const { port } = socket.address()
  await new Promise(resolve => socket.close(resolve))
  const env = {
    ...process.env, NODE_ENV: 'production', HOSTNAME: '127.0.0.1', PORT: String(port), NEXUS_LEGACY_FIXTURE: '1',
    DATABASE_URL: 'file:' + database.replaceAll('\\', '/'),
    NEXUS_READER_PASSWORD: randomUUID(), NEXUS_OPERATOR_PASSWORD: randomUUID(),
  }
  const schema = spawnSync(process.execPath, ['node_modules/prisma/build/index.js', 'db', 'push', '--skip-generate'], { env, encoding: 'utf8' })
  assert.equal(schema.status, 0, schema.stderr)
  server = spawn(process.execPath, ['.next/standalone/server.js'], { env, windowsHide: true, stdio: 'inherit' })
  const base = 'http://127.0.0.1:' + port
  let ready = false
  for (let attempt = 0; attempt < 80 && server.exitCode === null; attempt++) {
    try {
      ready = (await fetch(base)).ok
    } catch { /* Server is still binding. */ }
    if (ready) break
    await delay(250)
  }
  assert.ok(ready, 'Packaged dashboard did not become ready')
  const headers = { authorization: 'Basic ' + Buffer.from('reader:' + env.NEXUS_READER_PASSWORD).toString('base64') }
  assert.equal((await fetch(base + '/api/orders')).status, 401)
  assert.equal((await fetch(base + '/api/orders', { method: 'POST', headers })).status, 403)
  const orders = await fetch(base + '/api/orders', { headers })
  assert.equal(orders.status, 200)
  assert.deepEqual(await orders.json(), [])
  const kpis = await fetch(base + '/api/kpis', { headers })
  assert.equal(kpis.status, 200)
  assert.equal((await kpis.json()).missedRevenue, null)
  console.log('PASS packaged HTTP server, reader access, rejected writes and database-backed KPIs')
} finally {
  if (server && server.exitCode === null && server.signalCode === null) {
    const exited = once(server, 'exit')
    server.kill()
    await exited
  }
  await rm(directory, { recursive: true, force: true, maxRetries: 3 })
}

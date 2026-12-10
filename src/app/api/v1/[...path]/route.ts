const readPaths = new Set(['drivers', 'orders', 'warehouses', 'alerts', 'kpis', 'events'])
const writePath = /^(orders|orders\/[A-Za-z0-9_-]+\/(dispatch|events)|drivers\/[A-Za-z0-9_-]+\/telemetry|alerts\/[A-Za-z0-9_-]+\/resolve)$/

type Context = { params: Promise<{ path: string[] }> }

async function forward(request: Request, context: Context) {
  const path = (await context.params).path.join('/')
  const write = request.method === 'POST'
  if (write ? !writePath.test(path) : !readPaths.has(path))
    return Response.json({ error: 'Unknown operation' }, { status: 404 })

  const incoming = new URL(request.url)
  const site = request.headers.get('sec-fetch-site')
  const origin = request.headers.get('origin')
  // Standalone Next may normalize the URL hostname to localhost. The browser
  // sends the original authority in Host; forwarded hosts are never trusted.
  const authority = request.headers.get('host') ?? incoming.host
  if (write && ((site && site !== 'same-origin' && site !== 'none') || (origin && origin !== incoming.protocol + '//' + authority)))
    return Response.json({ error: 'Forbidden' }, { status: 403 })

  const port = process.env.NEXUS_API_PORT
  if (!port || !/^\d{1,5}$/.test(port) || Number(port) < 1 || Number(port) > 65535)
    return Response.json({ error: 'Operational API unavailable' }, { status: 503 })
  const target = new URL('/v1/' + path, 'http://127.0.0.1:' + port)
  target.search = incoming.search
  const headers = new Headers()
  for (const key of ['authorization', 'content-type', 'idempotency-key']) {
    const value = request.headers.get(key)
    if (value) headers.set(key, value)
  }
  try {
    const response = await fetch(target, {
      method: request.method, headers, body: write ? await request.text() : undefined,
      redirect: 'error', cache: 'no-store', signal: AbortSignal.timeout(10000),
    })
    const outgoing = new Headers({ 'cache-control': 'no-store' })
    for (const key of ['content-type', 'www-authenticate']) {
      const value = response.headers.get(key)
      if (value) outgoing.set(key, value)
    }
    return new Response(response.body, { status: response.status, headers: outgoing })
  } catch {
    return Response.json({ error: 'Operational API unavailable' }, { status: 503 })
  }
}

export { forward as GET, forward as POST }

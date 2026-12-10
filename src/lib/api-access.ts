import { createHash, timingSafeEqual } from 'node:crypto'

const digest = (text: string) => createHash('sha256').update(text).digest()

// Each deployment and its credentials are scoped to one operator database.
export function authorize(request: Request): Response | null {
  if (process.env.NEXUS_API_PORT || process.env.NEXUS_LEGACY_FIXTURE !== '1' || !process.env.DATABASE_URL?.startsWith('file:'))
    return Response.json({ error: 'Use the versioned operational API' }, { status: 410 })
  const header = request.headers.get('authorization') ?? ''
  const credential = /^Basic /i.test(header) ? Buffer.from(header.slice(6),'base64').toString('utf8') : ''
  const split = credential.indexOf(':')
  const role = credential.slice(0, split)
  const expected = role === 'operator' ? process.env.NEXUS_OPERATOR_PASSWORD :
    role === 'reader' ? process.env.NEXUS_READER_PASSWORD : undefined
  if (split < 0 || !expected || !timingSafeEqual(digest(expected), digest(credential.slice(split+1)))) {
    return new Response('Authentication required', {status:401,headers:{'WWW-Authenticate':'Basic realm="NEXUS", charset="UTF-8"','Cache-Control':'no-store'}})
  }
  if (!['GET','HEAD'].includes(request.method)) {
    const site = request.headers.get('sec-fetch-site')
    const origin = request.headers.get('origin')
    if (role !== 'operator' || (site && site !== 'same-origin' && site !== 'none') ||
      (origin && origin !== new URL(request.url).origin)) return new Response('Forbidden',{status:403})
  }
  return null
}

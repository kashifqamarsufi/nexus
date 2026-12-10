import { z } from 'zod'
import { reads, writes } from '@/lib/operational-contract'

const content = (schema: z.ZodType) => ({ 'application/json': { schema: z.toJSONSchema(schema, { target: 'draft-2020-12' }) } })
const response = (schema: z.ZodType) => ({
  '200': { description: 'Committed response', content: content(schema) },
  default: { description: 'Request rejected or service unavailable' },
})

export function GET() {
  const paths: Record<string, Record<string, unknown>> = {}
  for (const [name, schema] of Object.entries(reads)) {
    const parameters: object[] = (name === 'events' ? ['after'] : name === 'kpis' ? [] : ['limit','offset'])
      .map(name => ({ name, in: 'query', schema: { type: 'integer', minimum: name === 'limit' ? 1 : 0 } }))
    if (name==='drivers') for (const field of ['lng','lat','radiusMetres'])
      parameters.push({name:field,in:'query',description:'Supply all three fields for a geographic radius search.',
        schema:{type:'number'}})
    paths['/'+name] = { get: { parameters, responses: response(schema) } }
  }
  for (const [name, [body, result]] of Object.entries(writes)) {
    const parameters: object[] = [{ name: 'Idempotency-Key', in: 'header', required: true, schema: { type: 'string', format: 'uuid' } }]
    if (name.includes('{id}')) parameters.push({ name: 'id', in: 'path', required: true, schema: { type: 'string' } })
    const path = paths['/'+name] ??= {}
    path.post = { parameters, ...(body && {requestBody: {required: true, content: content(body)}}), responses: response(result) }
  }
  return Response.json({ openapi: '3.1.0', info: {title: 'NEXUS operational API', version: '1.0.0'},
    servers: [{url: '/api/v1'}], paths, security: [{basic: []}],
    components: { securitySchemes: { basic: {type: 'http', scheme: 'basic'} } } })
}

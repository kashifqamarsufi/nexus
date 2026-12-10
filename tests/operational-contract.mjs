import { readFileSync } from 'node:fs'
import { reads, writes } from '../src/lib/operational-contract.ts'

const samples = JSON.parse(readFileSync(0, 'utf8'))
for (const [name, schema] of Object.entries(reads)) schema.parse(samples.reads[name])
for (const [name, [, schema]] of Object.entries(writes)) schema.parse(samples.writes[name])
console.log('PASS versioned TypeScript schemas for all operational HTTP responses')

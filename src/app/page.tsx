import NexusDashboard from './dashboard'

export const dynamic = 'force-dynamic'

export default function Page() {
  const fixture = process.env.NEXUS_LEGACY_FIXTURE === '1' && process.env.DATABASE_URL?.startsWith('file:')
  return <NexusDashboard operational={Boolean(process.env.NEXUS_API_PORT) || !fixture} />
}

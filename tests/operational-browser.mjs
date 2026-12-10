import assert from 'node:assert/strict'
import { createRequire } from 'node:module'

const { chromium } = createRequire(import.meta.url)('playwright')

async function verify() {
  const base = process.env.NEXUS_BROWSER_URL
  assert.equal(new URL(base).hostname, '127.0.0.1')
  const browser = await chromium.launch({ channel: process.env.NEXUS_BROWSER_CHANNEL || 'msedge', headless: true })
  try {
    for (const width of [390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 },
        httpCredentials: {username: 'planner', password: process.env.Accounts__planner__Password, origin: base} })
      const errors = []
      page.on('pageerror', error => errors.push(error.message))
      await page.route('**/*', route => new URL(route.request().url()).origin === base ? route.continue() : route.abort())
      await page.goto(base)
      const create = page.getByRole('button', {name:'Create Order', exact:true})
      await create.waitFor()
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'viewport overflows at '+width)
      await page.getByRole('button',{name:'Driver Fleet'}).click()
      await page.getByPlaceholder('Search drivers...').waitFor()
      await page.getByText('Fixture',{exact:true}).first().waitFor()
      if (width === 1440) {
        const contract=await page.request.get(base+'/api/v1/openapi')
        assert.equal(contract.status(),200)
        const description=await contract.json()
        assert.equal(description.openapi,'3.1.0')
        for (const path of ['/orders','/drivers','/warehouses','/alerts','/kpis','/events'])
          assert.ok(description.paths[path].get.responses['200'])
        for (const path of ['/orders','/orders/{id}/dispatch','/orders/{id}/events',
                            '/drivers/{id}/telemetry','/alerts/{id}/resolve'])
          assert.ok(description.paths[path].post.parameters.some(parameter =>
            parameter.name==='Idempotency-Key' && parameter.required))
        assert.equal((await page.request.post(base+'/api/assign',{data:{orderId:'a'}})).status(),410)
        const rejected=await page.request.post(base+'/api/v1/orders',{
          headers:{origin:'https://other.invalid'},data:{}})
        assert.equal(rejected.status(),403)
        await create.click()
        await page.getByLabel('Order code').fill('browser-order')
        await page.getByLabel('Vendor', {exact:true}).fill('Browser fixture')
        await page.getByLabel('Delivery address').fill('Test address')
        await page.getByLabel('Latitude').fill('0')
        await page.getByLabel('Longitude').fill('1')
        const stored = page.waitForResponse(r => r.url() === base+'/api/v1/orders' && r.request().method()==='POST')
        await page.getByRole('button',{name:'Save order'}).click()
        const reply=await stored
        assert.equal(reply.status(),200,await reply.text())
        await page.getByRole('form',{name:'New delivery order'}).waitFor({state:'hidden'})
      }
      await page.route('**/api/v1/kpis', route => route.abort())
      await page.reload()
      await page.getByRole('alert').filter({hasText:'Dashboard unavailable'}).waitFor()
      await page.unroute('**/api/v1/kpis')
      await page.getByRole('button',{name:'Retry',exact:true}).click()
      await create.waitFor()
      assert.deepEqual(errors,[])
      await page.close()
      console.log('PASS packaged dashboard, real provider reads, transport outage and retry at width '+width)
    }
  } finally { await browser.close() }
}
verify().catch(error => { console.error(error); process.exitCode = 1 })

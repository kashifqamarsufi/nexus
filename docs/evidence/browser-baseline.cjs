/* Run from client/dist. Set NODE_PATH to a Playwright installation. */
const assert = require('node:assert/strict')
const { chromium } = require('playwright')
const fs = require('node:fs/promises')
const path = require('node:path')

async function observe(browser, width, offline) {
  const page = await browser.newPage({ viewport: { width, height: 900 } })
  let unavailable = offline
  const errors = []
  const requests = []
  page.on('pageerror', error => errors.push(error.message))
  await page.route('**/*', async route => {
    const url = new URL(route.request().url())
    if (url.hostname !== 'nexus.invalid') return route.abort()
    if (url.pathname.startsWith('/api/')) {
      requests.push(url.pathname)
      const data = unavailable ? { error: 'offline' } : url.pathname === '/api/kpis'
        ? { dailyLoad: 0, fleetSuccessRate: 0, missedRevenue: 0, activeDrivers: 0,
            totalDrivers: 0, activeOrders: 0, pendingOrders: 0, successfulToday: 0, unresolvedAlerts: 0 }
        : []
      return route.fulfill({ status: unavailable ? 503 : 200, json: data })
    }
    const file = path.join(process.cwd(), url.pathname === '/' ? 'index.html' : url.pathname)
    const types = { '.css': 'text/css', '.js': 'application/javascript', '.html': 'text/html', '.svg': 'image/svg+xml' }
    try {
      return await route.fulfill({ body: await fs.readFile(file), contentType: types[path.extname(file)] })
    } catch {
      return route.fulfill({ status: 404, body: '' })
    }
  })
  try {
    await page.goto('http://nexus.invalid/')
    await page.getByText(offline ? /Dashboard unavailable/ : 'Warehouse queue depth').first().waitFor()
    if (!offline) await page.locator('.leaflet-container').waitFor()
    const body = await page.locator('body').innerText()
    assert.deepEqual(errors, [], 'Dashboard raised an uncaught exception')
    assert.ok(body.trim(), 'Dashboard rendered an empty page')
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, 'Horizontal overflow')
    if (offline) {
      assert.match(body, /Dashboard unavailable/)
      assert.equal(await page.getByRole('button', {name:'Retry'}).count(), 1)
    } else {
      assert.match(body, /Warehouse queue depth/)
    }
    console.log(JSON.stringify({ width, offline, scrollWidth: await page.evaluate(() => document.documentElement.scrollWidth),
      bodyChars: body.length, errors, requests }))
    if (offline) {
      unavailable = false
      await page.getByRole('button', {name: 'Retry'}).click()
      await page.getByText('Warehouse queue depth').waitFor()
      await page.locator('.leaflet-container').waitFor()
      assert.deepEqual(errors, [], 'Dashboard failed while recovering')
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width)
    }
  } finally {
    await page.close()
  }
}

async function main() {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  try {
    for (const width of [390, 768, 1440]) {
      for (const offline of [false, true]) await observe(browser, width, offline)
    }
  } finally {
    await browser.close()
  }
}
main().catch(error => { console.error(error); process.exitCode = 1 })

// Run against the local app with seeded data. No submissions or model calls.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')

async function test() {
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || undefined })
  try {
    const page = await browser.newPage({ viewport: { width: 1380, height: 740 } })
    page.setDefaultTimeout(8000)
    const failures = []
    const calls = []
    page.on('pageerror', e => failures.push(e.message))
    page.on('response', r => {
      if (r.url().includes('/api/v1/') && r.status() >= 400) failures.push(r.url())
    })
    page.on('request', r => {
      if (r.url().includes('/api/v1/')) calls.push(new URL(r.url()).pathname)
    })
    await page.route('**/chat/sessions', route => route.request().method() === 'POST'
      ? route.fulfill({ json: { id: 'test', messages: [], start: Date.now() } })
      : route.continue())
    await page.goto(process.env.APP_URL || 'http://localhost:5173/market')
    const go = async i => {
      await page.locator('.side-menu .el-menu-item').nth(i).click()
      await page.waitForLoadState('networkidle')
    }
    await page.locator('.bar-column').first().waitFor()
    const fields = ['', '.materials-page input[maxlength="100"]', '.review-page input[placeholder="搜索商品名称"]',
                    '.category-search input', 'footer textarea']
    for (let i = 1; i < fields.length; i++) {
      await go(i)
      if (i === 3) {
        const next = page.locator('.knowledge-page .btn-next')
        if (await next.isEnabled()) {
          const result = page.waitForResponse(r => r.url().includes('/knowledge?page=2'))
          await next.click()
          const data = await (await result).json()
          assert.ok(data.items.length <= 10 && data.total > 10)
        }
      }
      await page.locator(fields[i]).first().fill('draft-' + i)
    }
    await page.locator('.folders button').first().waitFor()
    await page.waitForLoadState('networkidle')
    calls.length = 0
    for (let i = 0; i < fields.length; i++) {
      await go(i)
      if (i) assert.equal(await page.locator(fields[i]).first().inputValue(), 'draft-' + i)
    }
    assert.deepEqual(calls.filter(c => !c.endsWith('/notifications')), [])
    // Expire page data without advancing unrelated polling timers.
    await page.clock.setFixedTime(new Date(Date.now() + 6 * 60 * 1000))
    const reload = page.waitForResponse(r => r.url().includes('/materials/history?'))
    await go(1)
    assert.equal((await reload).status(), 200)
    assert.equal(await page.locator(fields[1]).first().inputValue(), 'draft-1')
    assert.deepEqual(failures, [])
    console.log('PASS navigation, form state, pagination, cached requests, TTL')
  } finally {
    await browser.close()
  }
}
test().catch(e => { console.error(e); process.exitCode = 1 })

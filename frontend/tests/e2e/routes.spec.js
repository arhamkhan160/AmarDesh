// Route checks: every page, hash route, role guard, deep link and static asset.
import { test, expect } from '@playwright/test'
import { open, h1, detail, watchErrors } from './helpers.js'

const HEADING = {
  issues: { citizen: 'What’s broken near you', authority: 'The city’s case file', admin: 'The city’s case file' },
  mine: 'Your cases on the record', report: 'File it. Pin it. Watch it get fixed.', map: 'Dhaka’s broken streets, mapped', queue: 'Today’s desk, worst first', overview: 'The state of the city',
}
// Which hash routes each role may open; anything else falls back to the role's home view.
const ALLOWED = {
  citizen: ['issues', 'map', 'mine', 'report'],
  authority: ['queue', 'map', 'issues'],
  admin: ['overview', 'map', 'issues'],
}
const HOME = { citizen: 'issues', authority: 'queue', admin: 'overview' }
const ROUTES = ['', 'issues', 'map', 'mine', 'report', 'queue', 'overview', 'nope', 'ISSUES', '/issues']
const heading = (view, role) => (typeof HEADING[view] === 'string' ? HEADING[view] : HEADING[view][role])

test.describe('landing page', () => {
  test('loads with title and no page errors', async ({ page }) => {
    const done = watchErrors(page)
    const r = await page.goto('/')
    expect(r.status()).toBe(200)
    await expect(page).toHaveTitle(/AmarDesh/)
    done()
  })

  test('every in-page anchor has a target', async ({ page }) => {
    await page.goto('/')
    const ids = await page.$$eval('a[href^="#"]', (as) => [...new Set(as.map((a) => a.getAttribute('href').slice(1)))])
    for (const id of ids) expect(await page.locator(`[id="${id}"]`).count(), `#${id}`).toBeGreaterThan(0)
  })

  test('every link into the app lands on a working view', async ({ page }) => {
    await page.goto('/')
    // relative hrefs (app/...) so the site also works under a subpath like GitHub Pages
    const hrefs = await page.$$eval('a[href^="app/"]', (as) => [...new Set(as.map((a) => a.href))])
    expect(hrefs.length).toBeGreaterThan(0)
    for (const href of hrefs) {
      await page.goto('about:blank')
      await page.goto(href)
      const view = new URL(href, 'http://x').hash.slice(1) || 'issues'
      await expect(h1(page), href).toHaveText(heading(view, 'citizen'))
    }
  })
})

test.describe('app hash routes per role', () => {
  for (const role of Object.keys(ALLOWED)) {
    for (const route of ROUTES) {
      const view = ALLOWED[role].includes(route.replace(/^\//, '')) ? route.replace(/^\//, '') : HOME[role] // app strips a leading '/'
      test(`${role} #${route} -> ${view}`, async ({ page }) => {
        const done = watchErrors(page)
        await open(page, role, route)
        await expect(h1(page)).toHaveText(heading(view, role))
        done()
      })
    }
  }

  test('nav tabs match role', async ({ page }) => {
    const tabs = { citizen: ['Issues', 'Map', 'Your reports'], authority: ['Queue', 'Map', 'All issues'], admin: ['Overview', 'Map', 'All issues'] }
    for (const [role, want] of Object.entries(tabs)) {
      await open(page, role)
      await expect(page.getByRole('navigation', { name: 'App' }).getByRole('link')).toHaveText(want)
    }
  })

  test('each nav tab is marked current on its own view', async ({ page }) => {
    await open(page, 'citizen')
    for (const name of ['Map', 'Your reports', 'Issues']) {
      const tab = page.getByRole('navigation', { name: 'App' }).getByRole('link', { name })
      await tab.click()
      await expect(tab).toHaveAttribute('aria-current', 'page')
    }
  })
})

test.describe('deep links', () => {
  test('#issues/<id> opens that issue', async ({ page }) => {
    await open(page, 'citizen', 'issues/2034')
    await expect(detail(page)).toHaveText('Open drain cover on the footpath')
  })

  test('#issues/<unknown id> falls back to first issue', async ({ page }) => {
    await open(page, 'citizen', 'issues/9999')
    await expect(detail(page)).toHaveText('Pothole by the bus stop')
  })

  test('#map/<id> marks that issue in the map list', async ({ page }) => {
    await open(page, 'citizen', 'map/2037')
    await expect(page.locator('.ad-maprow[aria-current="true"]')).toContainText('Fallen tree across one lane')
  })

  test('back button returns to previous view', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    await page.getByRole('navigation', { name: 'App' }).getByRole('link', { name: 'Map' }).click()
    await expect(h1(page)).toHaveText('Dhaka’s broken streets, mapped')
    await page.goBack()
    await expect(h1(page)).toHaveText('What’s broken near you')
  })
})

test.describe('static assets', () => {
  for (const path of ['/app/', '/favicon.svg', '/share.jpg', '/img/issues/pothole.jpg', '/img/issues/flood.jpg', '/img/issues/drain.jpg']) {
    test(`${path} is served`, async ({ request }) => {
      expect((await request.get(path)).status()).toBe(200)
    })
  }

  test('issue photos render (not broken)', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    const imgs = page.locator('img.ad-cat--photo')
    await expect(imgs.first()).toBeVisible()
    const broken = await imgs.evaluateAll((els) => els.filter((i) => !i.complete || i.naturalWidth === 0).map((i) => i.src))
    expect(broken).toEqual([])
  })
})

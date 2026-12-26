// User tests: what each role sees and can do.
import { test, expect } from '@playwright/test'
import { open, h1, detail, nav } from './helpers.js'

const rows = (page) => page.locator('.ad-list .ad-row')
const filter = (page, name) => page.getByRole('group', { name: 'Status' }).getByRole('button', { name: new RegExp(`^${name}`) })

test.describe('citizen', () => {
  test('sees report button and no office actions', async ({ page }) => {
    await open(page, 'citizen', 'issues/2040')
    await expect(page.getByRole('link', { name: 'Report a problem' })).toBeVisible()
    await expect(detail(page)).toHaveText('Rubbish pile on the corner')
    await expect(page.locator('.ad-detail').getByRole('button')).toHaveCount(0)
  })

  test('status filters show matching counts and rows', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    const want = { All: 9, Pending: 3, 'In progress': 3, Resolved: 2, Rejected: 1 }
    for (const [name, n] of Object.entries(want)) {
      const btn = filter(page, name)
      await expect(btn.locator('em')).toHaveText(String(n))
      await btn.click()
      await expect(btn).toHaveAttribute('aria-pressed', 'true')
      await expect(rows(page)).toHaveCount(n)
    }
  })

  test('category filter', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    await page.getByLabel('Category').selectOption('flood')
    await expect(rows(page)).toHaveCount(1)
    await expect(rows(page)).toContainText('Flooded lane after rain')
  })

  test('status and category filters combine', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    await filter(page, 'Resolved').click()
    await page.getByLabel('Category').selectOption('pothole')
    await expect(page.getByText('Nothing matches these filters.')).toBeVisible()
  })

  test('search matches title and area, case-insensitive', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    const search = page.getByRole('searchbox')
    await search.fill('MIRPUR')
    await expect(rows(page)).toHaveCount(1)
    await search.fill('lane')
    await expect(rows(page)).toHaveCount(2) // "Flooded lane", "Fallen tree across one lane"
    await search.fill('zzz')
    await expect(page.getByText('Nothing matches these filters.')).toBeVisible()
    await search.fill('')
    await expect(rows(page)).toHaveCount(9)
  })

  test('clicking a row opens its detail', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    await rows(page).filter({ hasText: 'Streetlight out three nights' }).click()
    await expect(page).toHaveURL(/#issues\/2039$/)
    await expect(detail(page)).toHaveText('Streetlight out three nights')
  })

  test('empty "Your reports" links to the report form', async ({ page }) => {
    await open(page, 'citizen', 'mine')
    await expect(page.getByText('You haven’t reported anything yet.')).toBeVisible()
    await page.locator('.ad-empty').getByRole('link', { name: 'Report your first problem' }).click()
    await expect(h1(page)).toContainText('Report a problem')
  })

  test('detail links to map and OpenStreetMap', async ({ page }) => {
    await open(page, 'citizen', 'issues/2041')
    await expect(page.getByRole('link', { name: 'Open in OpenStreetMap' })).toHaveAttribute('href', /mlat=23.8069&mlon=90.3687/)
    await page.getByRole('link', { name: 'See it on the map' }).click()
    await expect(page).toHaveURL(/#map\/2041$/)
  })
})

test.describe('role switch', () => {
  test('switches home view and persists on reload', async ({ page }) => {
    await open(page, 'citizen')
    await page.getByRole('radio', { name: 'Ward office' }).click()
    await expect(h1(page)).toContainText('Your ward’s queue')
    await expect(page).toHaveURL(/#queue$/)
    await page.reload()
    await expect(page.getByRole('radio', { name: 'Ward office' })).toBeChecked()
    await page.getByRole('radio', { name: 'Admin' }).click()
    await expect(h1(page)).toContainText('Across the city')
    await page.getByRole('radio', { name: 'Citizen' }).click()
    await expect(h1(page)).toContainText('Problems near you')
  })

  test('corrupt stored role does not crash the app', async ({ page }) => {
    await page.goto('/app/')
    await page.evaluate(() => localStorage.setItem('amardesh.role', '{not json'))
    await page.reload()
    await expect(h1(page)).toContainText('Problems near you')
  })
})

test.describe('ward office', () => {
  test('queue columns sorted by severity with counts', async ({ page }) => {
    await open(page, 'authority')
    await expect(page.getByRole('link', { name: 'Report a problem' })).toHaveCount(0)
    for (const [col, n] of [['pending', 3], ['in_progress', 3], ['resolved', 2]]) {
      await expect(page.locator(`#col-${col} em`)).toHaveText(String(n))
    }
    const sev = await page.locator('.ad-col--pending .ad-sev').allInnerTexts()
    expect(sev.map(Number)).toEqual([7.9, 5.1, 4.4])
    await expect(page.getByText('1 rejected')).toBeVisible()
  })

  test('sees office actions on issue detail', async ({ page }) => {
    await open(page, 'authority', 'issues/2040')
    await expect(page.locator('.ad-detail').getByRole('button', { name: 'Start work' })).toBeVisible()
    await expect(page.locator('.ad-detail').getByRole('button', { name: 'Reject' })).toBeVisible()
  })
})

test.describe('admin', () => {
  test('overview stats from seed data', async ({ page }) => {
    await open(page, 'admin')
    const stat = (label) => page.locator('.ad-stat').filter({ hasText: label }).locator('dd')
    await expect(stat('Open issues')).toHaveText('6')
    await expect(stat('In progress')).toHaveText('3')
    await expect(stat('Resolved')).toHaveText('2')
    await expect(stat('Average open severity')).toHaveText('6.5') // (8.2+6.0+7.3+5.1+4.4+7.9)/6
  })

  test('most severe open issues, top 3', async ({ page }) => {
    await open(page, 'admin')
    await expect(page.locator('.ad-urgent b')).toHaveText(['Pothole by the bus stop', 'Open drain cover on the footpath', 'Fallen tree across one lane'])
  })

  test('ward table lists every ward once', async ({ page }) => {
    await open(page, 'admin')
    await expect(page.locator('.ad-table tbody tr')).toHaveCount(9)
    await expect(page.locator('.ad-table tbody tr').filter({ hasText: 'Ward 22' })).toContainText('None open')
  })

  test('has no report button and no tab to "Your reports"', async ({ page }) => {
    await open(page, 'admin')
    await expect(nav(page).getByRole('link', { name: 'Your reports' })).toHaveCount(0)
    await expect(page.getByRole('link', { name: 'Report a problem' })).toHaveCount(0)
  })
})

test.describe('phone', () => {
  test.use({ viewport: { width: 375, height: 760 } })

  test('list and case take turns, and back returns to the same place', async ({ page }) => {
    await open(page, 'citizen', 'issues')
    await expect(detail(page)).toBeHidden()
    const last = rows(page).last()
    await last.scrollIntoViewIfNeeded()
    expect(await page.evaluate(() => scrollY)).toBeGreaterThan(0)
    await last.click()
    await expect(detail(page)).toBeInViewport()
    await expect(rows(page).first()).toBeHidden()
    await page.getByRole('link', { name: 'Back to the list' }).click()
    await expect(last).toBeInViewport()
  })

  test('a long link in a description does not push the page sideways', async ({ page }) => {
    await page.goto('/app/')
    await page.evaluate(() => localStorage.setItem('amardesh.edits', JSON.stringify({ 2041: { title: `Trucks${'parked'.repeat(20)}`, description: `https://example.com/${'a'.repeat(200)}` } })))
    await open(page, 'citizen', 'issues/2041')
    await expect(page.locator('.ad-desc')).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0)
  })
})

test('a file that is not a photo is refused, and a good one clears the error', async ({ page }) => {
  await open(page, 'citizen', 'report')
  await page.locator('#r-photo').setInputFiles({ name: 'a.jpg', mimeType: 'image/jpeg', buffer: Buffer.from('not a photo') })
  await expect(page.locator('#r-photo-err')).toContainText('won’t open as a photo')
  await page.locator('#r-photo').setInputFiles('public/img/issues/pothole.jpg')
  await expect(page.locator('#r-photo-err')).toHaveCount(0)
})

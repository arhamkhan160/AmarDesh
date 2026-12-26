// End-to-end workflows across roles: report -> office handles it -> citizen sees the result.
import { test, expect } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { open, h1, toast, watchErrors } from './helpers.js'

const PHOTO = fileURLToPath(new URL('../../public/img/issues/pothole.jpg', import.meta.url))
const role = (page, name) => page.getByRole('radio', { name }).click()
const card = (page, col, title) => page.locator(`.ad-col--${col} .ad-qcard`).filter({ hasText: title })

async function report(page, title, { located = false } = {}) {
  await page.getByRole('link', { name: 'Report a problem' }).first().click()
  await page.locator('#r-photo').setInputFiles(PHOTO)
  await page.getByRole('radio', { name: 'Pothole' }).check()
  await page.locator('#r-title').fill(title)
  await page.locator('#r-description').fill('Wheel-deep hole next to the mosque gate.')
  if (located) await page.locator('#r-where').click()
  else await page.getByLabel('Area, if you do not share your location').fill('Shyamoli')
  await page.getByRole('button', { name: 'Send report' }).click()
}

test('full lifecycle: report, start work, resolve, citizen sees it', async ({ page }) => {
  const done = watchErrors(page)
  const title = 'Hole by the mosque gate'
  await open(page, 'citizen', 'issues')

  // 1. Citizen reports
  await report(page, title)
  await expect(toast(page)).toHaveText('Sent to the ward office. You can follow it here.')
  await expect(page).toHaveURL(/#mine\/new-\d+$/)
  await expect(page.locator('#detail-h')).toHaveText(title)
  await expect(page.locator('.ad-facts .ad-chip')).toHaveText('Pending')
  await expect(page.locator('.ad-thread li')).toHaveText([/Report sent with 1 photo\./])
  await expect(page.getByRole('img', { name: `Photo sent with the report: ${title}` })).toBeVisible()

  // 2. Ward office starts work
  await role(page, 'Ward office')
  await expect(page.locator('#col-pending em')).toHaveText('4')
  await card(page, 'pending', title).getByRole('button', { name: 'Start work' }).click()
  await expect(toast(page)).toHaveText(`${title}: In progress`)
  await expect(card(page, 'in_progress', title)).toBeVisible()
  await expect(card(page, 'pending', title)).toHaveCount(0)

  // 3. Ward office resolves
  await card(page, 'in_progress', title).getByRole('button', { name: 'Mark resolved' }).click()
  await expect(card(page, 'resolved', title)).toBeVisible()
  await expect(page.locator('#col-resolved em')).toHaveText('3')

  // 4. Citizen sees the outcome, and it survives a reload
  await role(page, 'Citizen')
  await page.getByRole('navigation', { name: 'App' }).getByRole('link', { name: 'Your reports' }).click()
  await page.reload()
  await expect(page.locator('.ad-facts .ad-chip')).toHaveText('Resolved')
  await expect(page.locator('.ad-thread p')).toHaveText(['Report sent with 1 photo.', 'Crew assigned to the spot.', 'Fixed and checked on site.'])
  await expect(page.locator('.ad-thread__by').nth(1)).toContainText('Ward office')
  await expect(page.locator('.ad-steps li.is-done')).toHaveCount(3)

  // 5. Admin totals include it
  await role(page, 'Admin')
  await expect(page.locator('.ad-stat').filter({ hasText: 'Resolved' }).locator('dd')).toHaveText('3')
  done()
})

test('reject then reopen an issue', async ({ page }) => {
  await open(page, 'authority', 'issues/2040')
  await page.locator('.ad-detail').getByRole('button', { name: 'Reject' }).click()
  await page.getByLabel('Reason, sent to the reporter').selectOption('Already fixed.')
  await page.locator('.ad-detail').getByRole('button', { name: 'Reject report' }).click()
  await expect(page.locator('.ad-steps li')).toHaveText(['Rejected'])
  await expect(page.locator('.ad-thread p').last()).toHaveText('Already fixed.')
  await page.locator('.ad-detail').getByRole('button', { name: 'Reopen' }).click()
  await expect(page.locator('.ad-facts .ad-chip')).toHaveText('Pending')
  await expect(page.locator('.ad-thread p').last()).toHaveText('Reopened for review.')
  await expect(page.locator('.ad-thread__by').last()).toContainText('Ward 15 office')
})

test('reopen a resolved issue goes back to in progress', async ({ page }) => {
  await open(page, 'authority')
  await card(page, 'resolved', 'Flooded lane after rain').getByRole('button', { name: 'Reopen' }).click()
  await expect(card(page, 'in_progress', 'Flooded lane after rain')).toBeVisible()
  await expect(page.locator('#col-resolved em')).toHaveText('1')
})

test('rejected counter tracks rejections', async ({ page }) => {
  await open(page, 'authority')
  await expect(page.getByText('1 rejected')).toBeVisible()
  await card(page, 'pending', 'Rubbish pile on the corner').getByRole('button', { name: 'Reject' }).click()
  await page.getByRole('button', { name: 'Reject report' }).click()
  await expect(page.getByText('2 rejected')).toBeVisible()
})

test('admin sees office actions change open count', async ({ page }) => {
  await open(page, 'admin', 'issues/2034')
  await page.locator('.ad-detail').getByRole('button', { name: 'Start work' }).click()
  await page.locator('.ad-detail').getByRole('button', { name: 'Mark resolved' }).click()
  await page.getByRole('navigation', { name: 'App' }).getByRole('link', { name: 'Overview' }).click()
  await expect(page.locator('.ad-stat').filter({ hasText: 'Open issues' }).locator('dd')).toHaveText('5')
})

test('located report appears on the map; unlocated one does not', async ({ page, context }) => {
  await context.grantPermissions(['geolocation'])
  await context.setGeolocation({ latitude: 23.77, longitude: 90.36 })
  await open(page, 'citizen', 'issues')
  await report(page, 'Pinned pothole', { located: true })
  await report(page, 'Unpinned pothole')
  await page.getByRole('navigation', { name: 'App' }).getByRole('link', { name: 'Map' }).click()
  await expect(h1(page)).toContainText('Every report, on the map')
  await expect(page.locator('.ad-maprow').filter({ hasText: 'Pinned pothole' })).toBeVisible()
  await expect(page.locator('.ad-maprow').filter({ hasText: 'Unpinned pothole' })).toHaveCount(0)
})

test('map filters: open hides resolved and rejected', async ({ page }) => {
  await open(page, 'citizen', 'map')
  const show = (name) => page.getByRole('group', { name: 'Show' }).getByRole('button', { name, exact: true })
  await expect(page.locator('.ad-maprow')).toHaveCount(6)
  await show('All').click()
  await expect(page.locator('.ad-maprow')).toHaveCount(9)
  await show('Rejected').click()
  await expect(page.locator('.ad-maprow')).toHaveCount(1)
  await page.locator('.ad-maprow').click()
  await expect(page).toHaveURL(/#map\/2033$/)
})

test('two reports keep newest first in "Your reports"', async ({ page }) => {
  await open(page, 'citizen', 'issues')
  await report(page, 'First report')
  await report(page, 'Second report')
  await expect(page.locator('.ad-list .ad-row b')).toHaveText(['Second report', 'First report'])
})

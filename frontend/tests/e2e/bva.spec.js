// Boundary-value tests on the report form: required fields, whitespace, title length, error count.
import { test, expect } from '@playwright/test'
import { fileURLToPath } from 'node:url'
import { open, h1 } from './helpers.js'

const PHOTO = fileURLToPath(new URL('../../public/img/issues/pothole.jpg', import.meta.url))
const status = (page) => page.locator('.form__status')
const err = (page, id) => page.locator(`#r-${id}-err`)
const send = (page) => page.getByRole('button', { name: 'Send report' }).click()

async function fill(page, { photo = true, category = 'Garbage', title = 'Bins', area = 'Dhanmondi' } = {}) {
  if (photo) await page.locator('#r-photo').setInputFiles(PHOTO)
  if (category) await page.getByRole('radio', { name: category }).check()
  if (title != null) await page.locator('#r-title').fill(title)
  if (area != null) await page.getByLabel('Area, if you do not share your location').fill(area)
}

test.beforeEach(async ({ page }) => { await open(page, 'citizen', 'report') })

test('empty form: 4 errors, focus on first', async ({ page }) => {
  await send(page)
  await expect(status(page)).toHaveText('4 fields to fix.')
  for (const id of ['photo', 'category', 'title', 'where']) await expect(err(page, id)).toBeVisible()
  await expect(page.locator('#r-photo')).toBeFocused()
  await expect(page.locator('#r-title')).toHaveAttribute('aria-invalid', 'true')
})

test('one missing field: singular "1 field to fix."', async ({ page }) => {
  await fill(page, { photo: false })
  await send(page)
  await expect(status(page)).toHaveText('1 field to fix.')
  await expect(page.locator('#r-photo')).toBeFocused()
})

test('two missing fields: plural "2 fields to fix."', async ({ page }) => {
  await fill(page, { photo: false, category: null })
  await send(page)
  await expect(status(page)).toHaveText('2 fields to fix.')
})

for (const [name, title] of [['empty', ''], ['spaces only', '   '], ['tab+newline', '\t ']]) {
  test(`title ${name} is rejected`, async ({ page }) => {
    await fill(page, { title })
    await send(page)
    await expect(err(page, 'title')).toBeVisible()
    await expect(page.locator('#r-title')).toBeFocused()
  })
}

test('title of 1 char is accepted', async ({ page }) => {
  await fill(page, { title: 'X' })
  await send(page)
  await expect(page).toHaveURL(/#mine\/new-\d+$/)
  await expect(page.locator('#detail-h')).toHaveText('X')
})

test('title of 255 chars accepted, 256th char cut off', async ({ page }) => {
  const title = page.locator('#r-title')
  await title.fill('a'.repeat(254))
  await expect(title).toHaveValue('a'.repeat(254))
  await title.pressSequentially('bc') // type 255th and 256th
  await expect(title).toHaveValue('a'.repeat(254) + 'b')
  await fill(page, { title: null })
  await send(page)
  await expect(page.locator('#detail-h')).toHaveText('a'.repeat(254) + 'b')
})

test('title is trimmed on save', async ({ page }) => {
  await fill(page, { title: '  Bins  ' })
  await send(page)
  await expect(page.locator('#detail-h')).toHaveText('Bins')
})

test('area spaces-only is rejected when no location shared', async ({ page }) => {
  await fill(page, { area: '   ' })
  await send(page)
  await expect(err(page, 'where')).toHaveText('Share your location, or write the area.')
})

test('area of 1 char is accepted', async ({ page }) => {
  await fill(page, { area: 'M' })
  await send(page)
  await expect(page.locator('.ad-meta').first()).toContainText('· M')
})

test('empty description falls back to title', async ({ page }) => {
  await fill(page, { title: 'Bins overflowing' })
  await send(page)
  await expect(page.locator('.ad-desc')).toHaveText('Bins overflowing')
})

test('fixing errors and resubmitting clears them', async ({ page }) => {
  await send(page)
  await expect(status(page)).toHaveText('4 fields to fix.')
  await fill(page)
  await send(page)
  await expect(h1(page)).toContainText('Your reports')
})

test('shared location replaces the area requirement', async ({ page, context }) => {
  await context.grantPermissions(['geolocation'])
  await context.setGeolocation({ latitude: 23.81, longitude: 90.41, accuracy: 12.4 })
  await fill(page, { area: null })
  await page.locator('#r-where').click()
  await expect(page.locator('#r-where')).toHaveText('Location shared')
  await expect(page.getByText('Pinned within 12 m.')).toBeVisible()
  await send(page)
  await expect(page.locator('.ad-meta').first()).toContainText('Your location')
})

test('denied location shows guidance and still needs an area', async ({ page }) => {
  await fill(page, { area: null })
  await page.locator('#r-where').click()
  await expect(page.getByText('Location was not shared. Allow it in the browser, or pick the spot on the map.')).toBeVisible()
  await expect(page.locator('.ad-pin')).toBeVisible() // the way out: a map to pin the spot on
  await send(page)
  await expect(err(page, 'where')).toBeVisible()
})

test('photo picker accepts images only', async ({ page }) => {
  await expect(page.locator('#r-photo')).toHaveAttribute('accept', 'image/*')
})

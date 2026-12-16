import { expect } from '@playwright/test'

// Open the app as a role at a hash route, from a clean load.
export async function open(page, role = 'citizen', hash = '') {
  await page.goto('/app/')
  await page.evaluate((r) => localStorage.setItem('amardesh.role', JSON.stringify(r)), role)
  await page.goto('about:blank')
  await page.goto(`/app/#${hash}`)
}

export const h1 = (page) => page.getByRole('heading', { level: 1 })
export const detail = (page) => page.locator('#detail-h')
export const nav = (page) => page.getByRole('navigation', { name: 'App' })
export const toast = (page) => page.locator('.ad-toast')

// Fail any test that throws an uncaught page error.
export function watchErrors(page) {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  return () => expect(errors, 'uncaught page errors').toEqual([])
}

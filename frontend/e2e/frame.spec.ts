import { en } from '../src/text/en.ts'
import { es } from '../src/text/es.ts'
import { expect, mockApi, test } from './api.ts'
import { overview } from './overview.ts'

test('starts in English and keeps Spanish once chosen', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  await page.goto('/')
  const nav = page.getByRole('navigation')
  await expect(nav.getByRole('link', { name: en.navBoard })).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')

  await page.getByRole('button', { name: 'ES', exact: true }).click()
  await expect(nav.getByRole('link', { name: es.navBoard })).toBeVisible()
  await expect(nav.getByRole('link', { name: es.navNeedsYou })).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'es')
  await expect(page.getByRole('button', { name: 'ES', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  )

  await page.reload()
  await expect(nav.getByRole('link', { name: es.navBoard })).toBeVisible()
  await expect(page.locator('html')).toHaveAttribute('lang', 'es')
})

test('an address that is no screen says so and leads back', async ({ page }) => {
  await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  await page.goto('/nowhere')
  await expect(page.getByRole('heading', { name: en.notFound })).toBeVisible()
  await page.getByRole('link', { name: en.backHome }).click()
  await expect(page).toHaveURL('/')
})

test('the refresh button asks GitHub again', async ({ page }) => {
  const api = await mockApi(page, { 'GET /api/overview': { json: overview([]) } })
  const asked = () => api.requests.length
  await page.goto('/')
  await expect.poll(asked).toBeGreaterThan(0)
  const before = asked()
  const refreshed = page.waitForRequest((request) => request.url().includes('refresh=true'))
  await page.getByRole('button', { name: en.refresh }).click()
  await refreshed
  await expect.poll(asked).toBeGreaterThan(before)
})

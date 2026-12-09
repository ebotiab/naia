import { text } from '../src/text.ts'
import { expect, mockApi, test } from './api.ts'

// The frame of the visor (src/App.tsx): its addresses. The example's screens have their own
// tests, e2e/messages.spec.ts.
test('says so at an address with no screen, and leads back to the start', async ({ page }) => {
  await mockApi(page)
  await page.goto('/no/such/screen')
  await expect(page.getByRole('heading', { name: text.notFound })).toBeVisible()
  await page.getByRole('link', { name: text.backHome }).click()
  await expect(page).toHaveURL('/')
  await expect(page.getByRole('heading', { name: text.notFound })).toBeHidden()
})

import { text } from '../src/text.ts'
import { expect, mockApi, test } from './api.ts'

// The example's screens, src/messages/: these tests go when the example goes. They answer /api
// themselves: they check the visor, not the API (that is pytest's job).
const hello = { id: 1, text: 'Hello from the test', created_at: '2026-11-18T10:05:00Z' }

test('lists the messages from the API', async ({ page }) => {
  await mockApi(page, { 'GET /api/messages': { json: [hello] } })
  await page.goto('/')
  const messages = page.getByRole('list', { name: text.messages })
  await expect(messages.getByRole('listitem')).toHaveText([
    'Hello from the test 18 Nov 2026, 10:05',
  ])
})

test('says so when the API does not answer', async ({ page }) => {
  await mockApi(page, { 'GET /api/messages': { status: 503, json: { detail: 'down' } } })
  await page.goto('/')
  await expect(page.getByRole('alert')).toHaveText(text.unavailable)
})

// Nothing in the form refreshes the list: every successful change does (src/api/queryClient.ts).
test('adds a message and shows it without a reload', async ({ page }) => {
  const added = { id: 2, text: 'A new one', created_at: '2026-11-19T08:00:00Z' }
  const stored = [hello]
  const api = await mockApi(page, {
    'GET /api/messages': () => ({ json: stored }),
    'POST /api/messages': () => {
      stored.unshift(added)
      return { status: 201, json: added }
    },
  })
  await page.goto('/')
  await page.getByLabel(text.newMessage).fill('A new one')
  await page.getByRole('button', { name: text.add }).click()
  const messages = page.getByRole('list', { name: text.messages })
  await expect(messages.getByRole('listitem')).toHaveCount(2)
  await expect(messages.getByRole('listitem').first()).toContainText('A new one')
  await expect(page.getByLabel(text.newMessage)).toHaveValue('')
  expect(api.sent('POST /api/messages')).toEqual([{ text: 'A new one' }])
})

test('explains a message the API refuses, by the status of its answer', async ({ page }) => {
  await mockApi(page, { 'POST /api/messages': { status: 422, json: { detail: [] } } })
  await page.goto('/')
  await page.getByLabel(text.newMessage).fill('One the API will not take')
  await page.getByRole('button', { name: text.add }).click()
  await expect(page.getByRole('alert')).toHaveText(text.messageRefused)
})

test('opens a message at its own address', async ({ page }) => {
  await mockApi(page, {
    'GET /api/messages': { json: [hello] },
    'GET /api/messages/1': { json: hello },
  })
  await page.goto('/')
  await page.getByRole('link', { name: hello.text }).click()
  await expect(page).toHaveURL('/messages/1')
  await expect(page.getByRole('heading', { name: hello.text })).toBeVisible()
  // The address is enough: the screen loads the same after a reload or from a link.
  await page.reload()
  await expect(page.getByRole('heading', { name: hello.text })).toBeVisible()
  await page.getByRole('link', { name: text.allMessages }).click()
  await expect(page).toHaveURL('/')
})

test('says so when there is no such message', async ({ page }) => {
  await mockApi(page, {
    'GET /api/messages/7': { status: 404, json: { detail: 'No such message.' } },
  })
  await page.goto('/messages/7')
  await expect(page.getByRole('alert')).toHaveText(text.noSuchMessage)
})

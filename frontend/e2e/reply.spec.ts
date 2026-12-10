import { en } from '../src/text/en.ts'
import { es } from '../src/text/es.ts'
import { expect, mockApi, test } from './api.ts'
import { overview, plan, project, question, review, task } from './overview.ts'

// A session parked its task and asks the owner something: he reads it in "Needs you", answers
// with an option or his own words, and NaIA writes the answer on the task and tells the session.

const ISSUE = 'https://github.com/ebotiab/naia-sandbox/issues/7'
const SESSION = 'https://claude.ai/code/session_01'
const asking = task({ state: 'needs_you', reason: 'blocked', question: question() })
const told = { at: '2026-12-09T14:58:00Z', outcome: 'delivered' } as const

function board(...tasks: ReturnType<typeof task>[]) {
  return {
    'GET /api/overview': { json: overview([project('naia-sandbox', tasks)]) },
    'GET /api/session': { json: { token: 'the-token' } },
  }
}

test('a question shows what is asked, why, and the options, and sends the one he chose', async ({
  page,
}) => {
  const api = await mockApi(page, {
    ...board(asking),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.asks)
  await expect(card).not.toContainText(en.reasons.blocked.what)
  const options = card.getByRole('group', { name: question().text })
  await expect(options).toBeVisible()
  await expect(card).toContainText('It changes which days you see when you open the app.')
  await expect(options.getByRole('radio')).toHaveCount(2)
  await expect(options.getByText(en.recommended)).toHaveCount(1)
  await expect(options.getByRole('radio', { name: /It starts on Monday/ })).not.toBeChecked()
  const send = card.getByRole('button', { name: en.replySend })
  await expect(send).toBeDisabled()

  await options.getByRole('radio', { name: /It starts on Monday/ }).check()
  await expect(send).toBeEnabled()
  // Choosing is not sending.
  expect(api.sent('POST /api/reply')).toEqual([])
  await send.click()

  await expect(card.getByRole('status')).toHaveText(en.answeredGoesOn)
  expect(api.sent('POST /api/reply')).toEqual([
    {
      repo: 'ebotiab/naia-sandbox',
      issue: 7,
      question: 41,
      seal: 'a1b2c3d4e5f60718',
      option: 'It starts on Monday',
      text: '',
      approve: false,
    },
  ])
  const request = api.requests.find((r) => r.key === 'POST /api/reply')
  expect(request?.headers['x-naia-token']).toBe('the-token')
})

test('he can add his own words to an option, or answer with words alone', async ({ page }) => {
  const api = await mockApi(page, {
    ...board(asking),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('textbox', { name: en.replyWords }).fill('  Neither: start on Sunday. ')
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('status')).toBeVisible()
  expect(api.sent('POST /api/reply')).toEqual([
    {
      repo: 'ebotiab/naia-sandbox',
      issue: 7,
      question: 41,
      seal: 'a1b2c3d4e5f60718',
      option: null,
      text: 'Neither: start on Sunday.',
      approve: false,
    },
  ])
})

test('an open question takes only his words', async ({ page }) => {
  const open = task({
    state: 'needs_you',
    reason: 'blocked',
    question: question({ text: 'What should the button say?', options: [], why: null }),
  })
  await mockApi(page, board(open))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText('What should the button say?')
  await expect(card.getByRole('radio')).toHaveCount(0)
  const send = card.getByRole('button', { name: en.replySend })
  await expect(send).toBeDisabled()
  await card.getByRole('textbox', { name: en.replyWordsOnly }).fill('   ')
  await expect(send).toBeDisabled()
  await card.getByRole('textbox', { name: en.replyWordsOnly }).fill('Save')
  await expect(send).toBeEnabled()
})

test('a choice does not carry over to a question that was reworded meanwhile', async ({ page }) => {
  let reworded = false
  const second = task({
    state: 'needs_you',
    reason: 'blocked',
    question: question({ seal: 'ffffffffffffffff', text: 'Should the old plans be deleted?' }),
  })
  await mockApi(page, {
    'GET /api/session': { json: { token: 'the-token' } },
    'GET /api/overview': () => ({
      json: overview([project('naia-sandbox', [reworded ? second : asking])]),
    }),
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: /It starts on Monday/ }).check()
  reworded = true
  await page.getByRole('button', { name: en.refresh }).click()
  await expect(card).toContainText('Should the old plans be deleted?')
  await expect(card.getByRole('radio', { name: /It starts on Monday/ })).not.toBeChecked()
  await expect(card.getByRole('button', { name: en.replySend })).toBeDisabled()
})

test('what a session wrote is shown as text, never as a page', async ({ page }) => {
  const markup = '<b>bold</b> <img src=x onerror=alert(1)> [a link](https://example.com)'
  const odd = task({
    state: 'needs_you',
    reason: 'blocked',
    question: question({
      text: markup,
      why: markup,
      details: markup,
      options: [{ label: markup, recommended: false }],
    }),
  })
  await mockApi(page, board(odd))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByText(markup, { exact: true }).first()).toBeVisible()
  await expect(card.locator('b, img')).toHaveCount(0)
  await expect(card.locator('a[href*="example.com"]')).toHaveCount(0)
})

test('what the session added stays folded', async ({ page }) => {
  await mockApi(page, board(asking))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByText('I read Week.tsx.', { exact: false })).toBeHidden()
  await card.getByText(en.questionMore).click()
  await expect(card.getByText('I read Week.tsx.', { exact: false })).toBeVisible()
})

test('a refusal is said next to the button', async ({ page }) => {
  await mockApi(page, {
    ...board(asking),
    'POST /api/reply': {
      status: 409,
      json: { detail: 'The session asked something else since. Look at its new question.' },
    },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: /It starts on today/ }).check()
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('alert')).toHaveText(
    'The session asked something else since. Look at its new question.',
  )
})

test('an answer the session could not be told of says why at once', async ({ page }) => {
  await mockApi(page, {
    ...board(asking),
    'POST /api/reply': {
      json: {
        comment: `${ISSUE}#issuecomment-42`,
        told: { at: '2026-12-09T15:00:00Z', outcome: 'login' },
      },
    },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: /It starts on Monday/ }).check()
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('status')).toContainText(en.told.login)
})

test('an answer the session has not heard of says why and can be told again', async ({ page }) => {
  const unheard = task({
    state: 'needs_you',
    reason: 'unheard',
    question: question({ answered_at: '2026-12-09T14:40:00Z' }),
    told: { at: '2026-12-09T14:41:00Z', outcome: 'login' },
    session_url: SESSION,
  })
  const api = await mockApi(page, {
    ...board(unheard),
    'POST /api/tell': { json: told },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.reasons.unheard.what)
  await expect(card).toContainText(en.told.login)
  await expect(card).toContainText('claude auth login')
  // The question is answered: nothing to choose any more.
  await expect(card.getByRole('radio')).toHaveCount(0)
  await expect(card.getByRole('button', { name: en.replySend })).toHaveCount(0)
  await expect(card.getByRole('link', { name: en.openSession })).toHaveAttribute('href', SESSION)

  await card.getByRole('button', { name: en.tellAgain }).click()
  await expect(card.getByRole('status')).toHaveText(en.answeredGoesOn)
  expect(api.sent('POST /api/tell')).toEqual([{ repo: 'ebotiab/naia-sandbox', issue: 7 }])
  const request = api.requests.find((r) => r.key === 'POST /api/tell')
  expect(request?.headers['x-naia-token']).toBe('the-token')
})

test('an answer nobody told the session of yet offers to tell it', async ({ page }) => {
  const unheard = task({
    state: 'needs_you',
    reason: 'unheard',
    question: question({ answered_at: '2026-12-09T14:40:00Z' }),
  })
  await mockApi(page, {
    ...board(unheard),
    'POST /api/tell': { status: 409, json: { detail: 'The session was told a moment ago.' } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.notTold)
  await expect(card.getByRole('link', { name: en.openSession })).toHaveCount(0)
  await card.getByRole('button', { name: en.tell }).click()
  await expect(card.getByRole('alert')).toHaveText('The session was told a moment ago.')
})

test('on the board, a task he answered says that Claude goes on', async ({ page }) => {
  const going = task({
    state: 'in_progress',
    question: question({ answered_at: '2026-12-09T14:40:00Z' }),
    told,
  })
  await mockApi(page, board(going, task({ id: 'other', state: 'in_progress', title: 'Another' })))
  await page.goto('/board')
  const column = page.getByRole('region', { name: en.states.in_progress })
  await expect(column.getByText(en.answeredGoesOn)).toHaveCount(1)
})

test('a parked task whose session asked nothing is the card it was', async ({ page }) => {
  await mockApi(page, board(task({ state: 'needs_you', reason: 'blocked' })))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.reasons.blocked.what)
  await expect(card).toContainText(en.reasons.blocked.why)
  await expect(card.getByRole('button', { name: en.replySend })).toHaveCount(0)
  await expect(card.getByRole('link', { name: en.openOnGitHub })).toHaveAttribute('href', ISSUE)
})

test('the card speaks Spanish too', async ({ page }) => {
  await mockApi(page, board(asking))
  await page.goto('/')
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  const card = page.getByRole('article')
  await expect(card).toContainText(es.asks)
  await expect(card.getByRole('button', { name: es.replySend })).toBeVisible()
  await expect(card.getByText(es.recommended)).toBeVisible()
})

// A plan: what a session intends to build, shown before any code for him to approve or change.

const planning = task({
  state: 'needs_you',
  reason: 'blocked',
  title: 'Share a workout with a link',
  question: plan(),
})
const answer = { repo: 'ebotiab/naia-sandbox', issue: 7, question: 41, seal: 'a1b2c3d4e5f60718' }

test('a plan shows what will be built, the steps, what he will see, and what was decided', async ({
  page,
}) => {
  await mockApi(page, board(planning))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.proposes)
  await expect(card).not.toContainText(en.asks)
  await expect(card).toContainText('Each workout gets a "Share" button')
  await expect(card.getByRole('list', { name: en.planSteps }).getByRole('listitem')).toContainText([
    'Keep which workouts are shared',
    'Make the public page, read only',
    'Add the button, and a way to stop sharing',
  ])
  await expect(card).toContainText(en.planShows)
  await expect(card).toContainText('A new button on each workout and a public page.')
  await expect(card).toContainText(en.planDecisions)
  await expect(card).toContainText('The link never expires')
  await expect(card).toContainText(en.planRisks)
  await expect(card).toContainText('Whoever has the link sees the workout')
  await expect(card.getByText('Parts: API (standard)', { exact: false })).toBeHidden()
  // The two answers are NaIA's own words; nothing is chosen for him.
  await expect(card.getByRole('radio')).toHaveCount(2)
  await expect(card.getByRole('radio', { name: en.planApprove })).not.toBeChecked()
  await expect(card.getByRole('button', { name: en.replySend })).toBeDisabled()
})

test('approving a plan sends his approval, with a remark if he adds one', async ({ page }) => {
  const api = await mockApi(page, {
    ...board(planning),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.planApprove }).check()
  await card.getByRole('textbox', { name: en.planApproveWords }).fill('Keep it small.')
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('status')).toHaveText(en.answeredGoesOn)
  expect(api.sent('POST /api/reply')).toEqual([
    { ...answer, option: null, text: 'Keep it small.', approve: true },
  ])
})

test('asking for changes to a plan needs his words, and sends no approval', async ({ page }) => {
  const api = await mockApi(page, {
    ...board(planning),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.planChange }).check()
  const send = card.getByRole('button', { name: en.replySend })
  await expect(send).toBeDisabled()
  await card.getByRole('textbox', { name: en.planChangeWords }).fill('Make the link expire.')
  await send.click()
  await expect(card.getByRole('status')).toBeVisible()
  expect(api.sent('POST /api/reply')).toEqual([
    { ...answer, option: null, text: 'Make the link expire.', approve: false },
  ])
})

test('words alone do not answer a plan: he says whether he approves', async ({ page }) => {
  await mockApi(page, board(planning))
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('textbox').fill('Looks fine')
  await expect(card.getByRole('button', { name: en.replySend })).toBeDisabled()
})

test('a plan with only its summary is still a plan he can answer', async ({ page }) => {
  const bare = task({
    state: 'needs_you',
    reason: 'blocked',
    question: plan({ steps: [], shows: null, decisions: [], risks: null, details: null }),
  })
  await mockApi(page, board(bare))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.proposes)
  await expect(card.getByRole('list', { name: en.planSteps })).toHaveCount(0)
  await expect(card).not.toContainText(en.planRisks)
  await expect(card.getByRole('radio', { name: en.planApprove })).toBeVisible()
})

test('the plan card speaks Spanish too', async ({ page }) => {
  await mockApi(page, board(planning))
  await page.goto('/')
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  const card = page.getByRole('article')
  await expect(card).toContainText(es.proposes)
  await expect(card.getByRole('radio', { name: es.planApprove })).toBeVisible()
  await expect(card.getByRole('radio', { name: es.planChange })).toBeVisible()
})

test('a plan that does not all fit says so before he answers', async ({ page }) => {
  const long = task({ state: 'needs_you', reason: 'blocked', question: plan({ cut: true }) })
  await mockApi(page, board(long))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card.getByRole('note')).toHaveText(en.cutNote)
  await expect(card.getByRole('link', { name: en.openOnGitHub })).toHaveAttribute('href', ISSUE)
})

test('a plan and a question that show whole carry no such note', async ({ page }) => {
  await mockApi(
    page,
    board(planning, task({ id: 'q', state: 'needs_you', reason: 'blocked', question: question() })),
  )
  await page.goto('/')
  await expect(page.getByRole('article')).toHaveCount(2)
  await expect(page.getByRole('note')).toHaveCount(0)
})

test('a question that does not all fit says so too', async ({ page }) => {
  const long = task({ state: 'needs_you', reason: 'blocked', question: question({ cut: true }) })
  await mockApi(page, board(long))
  await page.goto('/')
  await expect(page.getByRole('article').getByRole('note')).toHaveText(en.cutNote)
})

// A review that was not settled: the reviewer still objects, or never answered, and the session
// asks him. He passes the change as it is, or says what to do.

const HEAD = 'a'.repeat(40)
const FINDINGS = ['Return zero for an empty message list', 'Sort by descending length']
const unsettled = task({
  state: 'needs_you',
  reason: 'blocked',
  title: 'Add figures about messages',
  pull: { number: 14, url: 'https://github.com/ebotiab/naia-sandbox/pull/14' },
  head: HEAD,
  review: 'problems',
  findings: FINDINGS,
  question: review(),
})

test('a review shows what is not settled, what the reviewer wrote and what Claude thinks', async ({
  page,
}) => {
  await mockApi(page, board(unsettled))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.unsettled)
  await expect(card).toContainText('The reviewer still objects to one thing after three tries.')
  await expect(
    card.getByRole('list', { name: en.reviewFound }).getByRole('listitem'),
  ).toContainText(FINDINGS)
  await expect(card).toContainText(en.reviewThinks)
  await expect(card).toContainText('The list is never empty there')
  await expect(card.getByText('Tried a guard', { exact: false })).toBeHidden()
  // The two answers are NaIA's own words; nothing is chosen for him.
  await expect(card.getByRole('radio')).toHaveCount(2)
  await expect(card.getByRole('radio', { name: en.reviewPass })).not.toBeChecked()
  await expect(card.getByRole('button', { name: en.replySend })).toBeDisabled()
  await expect(card).toContainText(en.reviewNote)
})

test('merging it as it is sends his pass for the commit he was shown', async ({ page }) => {
  const api = await mockApi(page, {
    ...board(unsettled),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.reviewPass }).check()
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('status')).toHaveText(en.reviewPassed)
  expect(api.sent('POST /api/reply')).toEqual([
    { ...answer, option: null, text: '', approve: true, head: HEAD },
  ])
})

test('saying what to do instead needs his words, and passes nothing', async ({ page }) => {
  const api = await mockApi(page, {
    ...board(unsettled),
    'POST /api/reply': { json: { comment: `${ISSUE}#issuecomment-42`, told } },
  })
  await page.goto('/')
  const card = page.getByRole('article')
  await card.getByRole('radio', { name: en.reviewChange }).check()
  await expect(card.getByRole('button', { name: en.replySend })).toBeDisabled()
  await card.getByRole('textbox', { name: en.reviewChangeWords }).fill('Fix it as it says.')
  await card.getByRole('button', { name: en.replySend }).click()
  await expect(card.getByRole('status')).toHaveText(en.answeredGoesOn)
  expect(api.sent('POST /api/reply')).toEqual([
    { ...answer, option: null, text: 'Fix it as it says.', approve: false, head: null },
  ])
})

test('a change nobody reviewed says so next to the button', async ({ page }) => {
  const unread = { ...unsettled, review: 'waiting' as const, findings: [] }
  await mockApi(page, board(unread))
  await page.goto('/')
  const card = page.getByRole('article')
  await expect(card).toContainText(en.reviewSilent)
  await expect(card.getByRole('list', { name: en.reviewFound })).toHaveCount(0)
  await expect(card).toContainText(en.reviewNoteUnread)
  await expect(card).not.toContainText(en.reviewNote)
})

test('findings NaIA could not read are looked for on GitHub', async ({ page }) => {
  await mockApi(page, board({ ...unsettled, findings: [] }))
  await page.goto('/')
  await expect(page.getByRole('article')).toContainText(en.reviewElsewhere)
})

test('a review whose change is gone cannot be passed', async ({ page }) => {
  await mockApi(page, board({ ...unsettled, pull: null, head: null }))
  await page.goto('/')
  await expect(page.getByRole('article').getByRole('radio', { name: en.reviewPass })).toBeDisabled()
})

test('the review card speaks Spanish too', async ({ page }) => {
  await mockApi(page, board(unsettled))
  await page.goto('/')
  await page.getByRole('button', { name: 'ES', exact: true }).click()
  const card = page.getByRole('article')
  await expect(card).toContainText(es.unsettled)
  await expect(card.getByRole('radio', { name: es.reviewPass })).toBeVisible()
  await expect(card.getByRole('radio', { name: es.reviewChange })).toBeVisible()
})

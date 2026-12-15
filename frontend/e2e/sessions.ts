import type { components } from '../src/api/schema.d.ts'

export type SessionView = components['schemas']['SessionView']

/** A session as GET /api/sessions answers it: working, with its page, unless told otherwise. */
export function session(number: number, fields: Partial<SessionView> = {}): SessionView {
  return {
    project: 'naia-sandbox',
    repo: 'ebotiab/naia-sandbox',
    issue: { number, url: `https://github.com/ebotiab/naia-sandbox/issues/${number}` },
    title: `Task ${number}`,
    launched_at: '2026-12-09T14:30:00Z',
    session_url: `https://claude.ai/code/session_${number}`,
    engine: 'claude',
    status: 'working',
    ...fields,
  }
}

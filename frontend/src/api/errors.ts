// What went wrong with a request. The typed client reports a failed request as the body of the
// API's answer, without its HTTP status, so a screen could not tell a 404 from a 422. keepStatus
// (a middleware of the client, src/api/client.ts) copies the status into that body; statusOf reads
// it back and problem turns it into what the screen says.
import type { Text } from '../text/locales.ts'

/** The same answer, with its HTTP status inside the body when the request failed. */
export async function keepStatus(response: Response): Promise<Response | undefined> {
  if (response.ok) return undefined
  const { status, statusText } = response
  const raw = await response.clone().text()
  let body: unknown
  try {
    body = JSON.parse(raw)
  } catch {
    body = raw
  }
  const fields = typeof body === 'object' && body !== null ? body : { detail: body }
  return Response.json({ ...fields, status }, { status, statusText })
}

/** The HTTP status of a failed request; undefined when the API did not answer at all. */
export function statusOf(error: unknown): number | undefined {
  if (typeof error !== 'object' || error === null || !('status' in error)) return undefined
  return typeof error.status === 'number' ? error.status : undefined
}

/**
 * What to tell the owner about a failed request: the words `says` gives for its status, or that
 * NaIA is not answering.
 *
 *   {overview.isError && <p role="alert">{problem(overview.error, text)}</p>}
 */
export function problem(error: unknown, text: Text, says: Record<number, string> = {}): string {
  return says[statusOf(error) ?? 0] ?? text.unavailable
}

/**
 * The sentence the API gave for a request it refused (`detail`): NaIA's API writes it for the
 * owner. Undefined when there is none, or when it is not a sentence (a validation list).
 */
export function detailOf(error: unknown): string | undefined {
  if (typeof error !== 'object' || error === null || !('detail' in error)) return undefined
  return typeof error.detail === 'string' ? error.detail : undefined
}

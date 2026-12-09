import { Link, useParams } from 'react-router'

import { $api } from '../api/client'
import { problem } from '../api/errors'
import { formatDate } from '../lib/format'
import { text } from '../text'

/** The example's second screen, /messages/:id: one message, read with the id in the address. */
export function MessagePage() {
  const id = Number(useParams().id)
  const message = $api.useQuery('get', '/api/messages/{message_id}', {
    params: { path: { message_id: id } },
  })
  // Not a number (422) or no such message (404): either way, nothing lives at this address.
  const missing = { 404: text.noSuchMessage, 422: text.noSuchMessage }
  return (
    <>
      {message.isPending && <p>{text.loading}</p>}
      {message.isError && <p role="alert">{problem(message.error, missing)}</p>}
      {message.data && (
        <>
          <h1>{message.data.text}</h1>
          <p>
            <time dateTime={message.data.created_at}>{formatDate(message.data.created_at)}</time>
          </p>
        </>
      )}
      <p>
        <Link to="/">{text.allMessages}</Link>
      </p>
    </>
  )
}

import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'

import { $api } from '../api/client'
import { problem } from '../api/errors'
import { formatDate } from '../lib/format'
import { text } from '../text'

/** The example screen: the messages, newest first, and a form that adds one. */
export function MessageList() {
  const messages = $api.useQuery('get', '/api/messages')
  return (
    <>
      <h1>{text.messages}</h1>
      <NewMessage />
      {messages.isPending && <p>{text.loading}</p>}
      {messages.isError && <p role="alert">{problem(messages.error)}</p>}
      {messages.data && (
        <ul aria-label={text.messages}>
          {messages.data.map((message) => (
            <li key={message.id}>
              <Link to={`/messages/${message.id}`}>{message.text}</Link>{' '}
              <time dateTime={message.created_at}>{formatDate(message.created_at)}</time>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

function NewMessage() {
  const [draft, setDraft] = useState('')
  const create = $api.useMutation('post', '/api/messages')

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    // The list refreshes by itself (src/api/queryClient.ts); only this form knows to clear itself.
    create.mutate({ body: { text: draft } }, { onSuccess: () => setDraft('') })
  }

  return (
    <form onSubmit={submit}>
      <label>
        {text.newMessage}
        <input required value={draft} onChange={(event) => setDraft(event.target.value)} />
      </label>
      {create.error && <p role="alert">{problem(create.error, { 422: text.messageRefused })}</p>}
      <button type="submit" disabled={create.isPending}>
        {text.add}
      </button>
    </form>
  )
}

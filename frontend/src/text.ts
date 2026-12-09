// Everything the visor says, in one place. To change its language, translate these strings and set
// `interface_language` (copier update --data interface_language=…), which sets LOCALE below and
// `<html lang>` in index.html. The browser tests read this file too, so they follow a translation.

/** How dates and numbers are formatted (src/lib/format.ts); also the browser tests' locale. */
export const LOCALE = 'en-GB'

export const text = {
  loading: 'Loading…',
  unavailable: 'The API is not responding. Try again later.',
  notFound: 'There is nothing at this address.',
  backHome: 'Back to the start',
  // The example's screens (src/messages/): these go when the example goes.
  messages: 'Messages',
  newMessage: 'New message',
  add: 'Add',
  messageRefused: 'A message needs between 1 and 280 characters.',
  noSuchMessage: 'There is no such message.',
  allMessages: 'All messages',
}

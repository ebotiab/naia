// Typed client for the API. `schema.d.ts` is generated from backend/openapi.json (`make types`):
// never edit it by hand, and regenerate it whenever an API route or model changes.
import createFetchClient from 'openapi-fetch'
import createQueryHooks from 'openapi-react-query'

import { keepStatus } from './errors'
import type { paths } from './schema'

// Same origin everywhere: in development Vite proxies /api to the local API, and in production
// Vercel routes /api to the API (vercel.json). No CORS, no API URL in the bundle.
export const api = createFetchClient<paths>()
api.use({ onResponse: ({ response }) => keepStatus(response) })

// What screens use: React Query hooks typed from the same schema, so a wrong path, parameter or
// field fails `make check`. Their cache follows one policy, src/api/queryClient.ts.
//
//   const messages = $api.useQuery('get', '/api/messages')
//   const create = $api.useMutation('post', '/api/messages')
//   create.mutate({ body: { text } }, { onSuccess: () => setText('') })
export const $api = createQueryHooks(api)

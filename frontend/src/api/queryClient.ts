// The visor's one cache policy (TanStack Query). Screens read with $api.useQuery and change with
// $api.useMutation (src/api/client.ts); what happens around a request is decided here, once.
import { MutationCache, QueryClient } from '@tanstack/react-query'

import { statusOf } from './errors'

export const queryClient: QueryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // A 4xx is an answer: asking again does not change it. Anything else gets one more try.
      retry: (failures, error) => failures < 1 && (statusOf(error) ?? 500) >= 500,
    },
  },
  mutationCache: new MutationCache({
    // After any successful change, refetch what is on screen. A form never lists the queries its
    // change affects: it calls mutate(…, { onSuccess }) for what only it knows (closing, clearing).
    onSuccess: () => queryClient.invalidateQueries(),
    // After a change the API refused, too: a refusal means the screen is out of date (the task
    // moved on, or NaIA restarted and its token changed), so read everything again.
    onError: () => queryClient.invalidateQueries(),
  }),
})

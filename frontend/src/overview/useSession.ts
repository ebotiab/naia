import { $api } from '../api/client'

/**
 * The token of this start of NaIA, which every request that changes something must carry
 * (`X-NaIA-Token`; api/guard.py in the backend). Undefined until it has been read.
 */
export function useOwnerToken(): string | undefined {
  // It changes only when NaIA restarts; a refused change then reads it again (api/queryClient.ts).
  return $api.useQuery('get', '/api/session', {}, { staleTime: Infinity }).data?.token
}

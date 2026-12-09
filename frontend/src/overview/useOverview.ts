import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { $api, api } from '../api/client'
import type { components } from '../api/schema'

export type Overview = components['schemas']['Overview']
export type ProjectView = components['schemas']['ProjectView']
export type Task = components['schemas']['Task']
export type State = Task['state']

/** How often the visor asks NaIA again by itself. NaIA keeps GitHub's answers for as long. */
const EVERY = 30_000

/**
 * Everything the visor shows: every project with its tasks (GET /api/overview), asked again every
 * half minute. `refresh` asks GitHub right now instead of using what NaIA kept.
 */
export function useOverview() {
  const client = useQueryClient()
  const query = $api.useQuery('get', '/api/overview', {}, { refetchInterval: EVERY })
  const [refreshing, setRefreshing] = useState(false)

  async function refresh() {
    setRefreshing(true)
    try {
      const { data } = await api.GET('/api/overview', { params: { query: { refresh: true } } })
      if (data) client.setQueryData($api.queryOptions('get', '/api/overview', {}).queryKey, data)
    } finally {
      setRefreshing(false)
    }
  }

  return { ...query, refresh, refreshing }
}

/** Every task of every project, in the order the API gives them. */
export function allTasks(overview: Overview | undefined): Task[] {
  return overview?.projects.flatMap((project) => project.tasks) ?? []
}

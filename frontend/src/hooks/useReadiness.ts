import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api';

export interface HealthStatus {
  status: 'ok' | 'degraded' | 'down';
  checks: Record<string, 'ok' | 'fail'>;
}

/** Polls GET /ready. A 503 is data (a dependency is down), not an error. */
export function useReadiness() {
  return useQuery({
    queryKey: ['system', 'ready'],
    queryFn: ({ signal }) => apiFetch<HealthStatus>('/ready', { signal, acceptStatuses: [503] }),
    refetchInterval: 15_000,
    retry: false,
  });
}

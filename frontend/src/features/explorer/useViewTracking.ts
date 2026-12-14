import { useEffect } from 'react';

import { useAuthStore } from '@/features/auth/store';
import { recordViews } from '@/features/dashboard/api';

const MAX_SECONDS = 3600;
const wallClock = () => Date.now();

/**
 * Counts how long a structure stays selected and reports it once the selection changes or the
 * page closes (POST /progress/views). Signed-in users only; failures are ignored (best effort).
 */
export function useViewTracking(
  structureId: string | null | undefined,
  now: () => number = wallClock,
) {
  const loggedIn = useAuthStore((s) => s.status === 'authenticated');
  useEffect(() => {
    if (!structureId || !loggedIn) return;
    const started = now();
    return () => {
      const seconds = Math.min(MAX_SECONDS, Math.round((now() - started) / 1000));
      void recordViews([{ structure_id: structureId, seconds }]).catch(() => undefined);
    };
  }, [structureId, loggedIn, now]);
}

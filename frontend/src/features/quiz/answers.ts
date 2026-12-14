import type { GivenAnswer, Pair, PublicQuestion } from './api';

/** Whether a question has an answer worth counting as "answered" in the navigator. */
export function isAnswered(q: PublicQuestion, a: GivenAnswer | undefined): boolean {
  if (!a) return false;
  if (q.type === 'find_in_3d') return Boolean(a.structure_id);
  if (q.type === 'match') return (a.pairs?.length ?? 0) > 0;
  return (a.option_ids?.length ?? 0) > 0;
}

/** single: replace; multi: toggle. */
export function chooseOption(
  q: PublicQuestion,
  current: GivenAnswer | undefined,
  optionId: string,
): GivenAnswer {
  if (q.type === 'single') return { option_ids: [optionId] };
  const ids = new Set(current?.option_ids ?? []);
  if (ids.has(optionId)) ids.delete(optionId);
  else ids.add(optionId);
  return { option_ids: [...ids] };
}

/** Set (or clear with right = '') the partner of one left item; a right item is used once. */
export function setPair(
  current: GivenAnswer | undefined,
  left: string,
  right: string,
): GivenAnswer {
  const pairs: Pair[] = (current?.pairs ?? []).filter(
    (p) => p.left !== left && (right === '' || p.right !== right),
  );
  if (right) pairs.push({ left, right });
  return { pairs };
}

/** Seconds left until the deadline (never negative); null when there is no time limit. */
export function secondsLeft(deadline: string | null, now: number): number | null {
  if (!deadline) return null;
  return Math.max(0, Math.floor((Date.parse(deadline) - now) / 1000));
}

export function formatClock(total: number): string {
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

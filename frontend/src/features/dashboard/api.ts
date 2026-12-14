import type { AttemptSummary } from '@/features/quiz/api';
import { apiFetch } from '@/lib/api';

export interface ProgressSummary {
  overall_mastery: number;
  structures_viewed: number;
  structures_total: number;
  quizzes_taken: number;
  avg_score: number | null;
  time_spent_sec: number;
  weekly_time: { date: string; seconds: number }[];
  groups: { group: string; name: string; mastery: number }[];
  recent_attempts: AttemptSummary[];
  recommendations: {
    kind: 'review_group' | 'take_quiz' | 'explore_model';
    title: string;
    target?: string | null;
  }[];
}

export interface BookmarkedStructure {
  id: string;
  code: string;
  names: { latin: string; uz?: string | null; en?: string | null };
}

const loc = (locale: string) => `locale=${locale.startsWith('uz') ? 'uz' : 'en'}`;

export const getSummary = (locale: string) =>
  apiFetch<ProgressSummary>(`/progress/summary?${loc(locale)}`);

export const getBookmarks = () => apiFetch<BookmarkedStructure[]>('/bookmarks');

export const setBookmark = (structureId: string, on: boolean) =>
  apiFetch<undefined>(`/bookmarks/${structureId}`, { method: on ? 'PUT' : 'DELETE' });

export const recordViews = (items: { structure_id: string; seconds: number }[]) =>
  apiFetch<undefined>('/progress/views', { method: 'POST', body: { items } });

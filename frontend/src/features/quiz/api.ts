import { apiFetch } from '@/lib/api';

export type QuestionType = 'single' | 'multi' | 'find_in_3d' | 'match';
export type AttemptStatus = 'in_progress' | 'submitted' | 'expired';

export interface Quiz {
  id: string;
  code: string;
  title: string;
  description: string | null;
  question_count: number;
  time_limit_sec: number | null;
  model_code: string | null;
}

export interface Option {
  id: string;
  text: string;
}

/** Sent during an attempt; never contains correctness data (SRS QZ-02). */
export interface PublicQuestion {
  id: string;
  order: number;
  type: QuestionType;
  prompt: string;
  options?: Option[] | null;
  match_left?: Option[] | null;
  match_right?: Option[] | null;
  model_code?: string | null;
  is_demo: boolean;
  review_status: string;
}

export interface Pair {
  left: string;
  right: string;
}

export interface GivenAnswer {
  option_ids?: string[] | null;
  structure_id?: string | null;
  pairs?: Pair[] | null;
}

export interface Attempt {
  id: string;
  quiz: Quiz;
  started_at: string;
  deadline_at: string | null;
  status: AttemptStatus;
  questions: PublicQuestion[];
  answers: Record<string, GivenAnswer>;
}

export interface AttemptSummary {
  id: string;
  quiz_id: string;
  quiz_title: string;
  started_at: string;
  submitted_at: string | null;
  status: AttemptStatus;
  score: number | null;
  max_score: number | null;
}

export interface ResultItem {
  question: PublicQuestion;
  given: GivenAnswer | null;
  points: number;
  correct: { option_ids?: string[] | null; structure_id?: string | null; pairs?: Pair[] | null };
  explanation: string | null;
  structure_code: string | null;
}

export interface AttemptResult {
  attempt: AttemptSummary;
  score: number;
  max_score: number;
  percent: number;
  duration_sec: number;
  items: ResultItem[];
}

const loc = (locale: string) => `locale=${locale.startsWith('uz') ? 'uz' : 'en'}`;

export const listQuizzes = (locale: string) => apiFetch<Quiz[]>(`/quizzes?${loc(locale)}`);

export const startAttempt = (quizId: string, locale: string) =>
  apiFetch<Attempt>(`/quiz/attempts?${loc(locale)}`, { method: 'POST', body: { quiz_id: quizId } });

export const getAttempt = (id: string, locale: string) =>
  apiFetch<Attempt>(`/quiz/attempts/${id}?${loc(locale)}`);

export const saveAnswer = (attemptId: string, questionId: string, body: GivenAnswer) =>
  apiFetch<undefined>(`/quiz/attempts/${attemptId}/answers/${questionId}`, {
    method: 'PUT',
    body,
  });

export const submitAttempt = (id: string, locale: string) =>
  apiFetch<AttemptResult>(`/quiz/attempts/${id}/submit?${loc(locale)}`, { method: 'POST' });

export const getResult = (id: string, locale: string) =>
  apiFetch<AttemptResult>(`/quiz/attempts/${id}/result?${loc(locale)}`);

/** Spaced repetition summary (ADR-070). */
export interface ReviewStatus {
  due: number;
  total: number;
  boxes: number[];
  next_due_at: string | null;
}

export const getReviewStatus = () => apiFetch<ReviewStatus>('/quiz/review');

export const startReview = (locale: string) =>
  apiFetch<Attempt>(`/quiz/review?${loc(locale)}`, { method: 'POST' });

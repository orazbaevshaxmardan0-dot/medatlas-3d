import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';

import { useAuthStore } from '@/features/auth/store';
import { setLocale } from '@/lib/i18n';
import { renderRoute } from '@/test/render';
import { json, routeApi, testUser } from '@/test/session';

import type { Attempt, AttemptResult, PublicQuestion } from './api';
import { chooseOption, formatClock, isAnswered, secondsLeft, setPair } from './answers';

const single: PublicQuestion = {
  id: 'q1',
  order: 1,
  type: 'single',
  prompt: '«Oysimon suyak» ning lotincha nomi qaysi?',
  options: [
    { id: 'a1', text: 'Os lunatum' },
    { id: 'a2', text: 'Os hamatum' },
  ],
  is_demo: false,
  review_status: 'draft',
};
const match: PublicQuestion = {
  id: 'q2',
  order: 2,
  type: 'match',
  prompt: 'Moslang',
  match_left: [
    { id: 'p1', text: 'Os lunatum' },
    { id: 'p2', text: 'Os hamatum' },
  ],
  match_right: [
    { id: 'r1', text: 'Ilmoqsimon suyak' },
    { id: 'r2', text: 'Oysimon suyak' },
  ],
  is_demo: false,
  review_status: 'draft',
};

const attempt = (over: Partial<Attempt> = {}): Attempt => ({
  id: 'att1',
  quiz: {
    id: 'quiz1',
    code: 'carpus',
    title: 'Kaft usti suyaklari',
    description: null,
    question_count: 2,
    time_limit_sec: 480,
    model_code: 'demo_upper_limb',
  },
  started_at: new Date().toISOString(),
  deadline_at: new Date(Date.now() + 5 * 60_000).toISOString(),
  status: 'in_progress',
  questions: [single, match],
  answers: {},
  ...over,
});

const result: AttemptResult = {
  attempt: {
    id: 'att1',
    quiz_id: 'quiz1',
    quiz_title: 'Kaft usti suyaklari',
    started_at: '2026-12-12T10:00:00Z',
    submitted_at: '2026-12-12T10:03:00Z',
    status: 'submitted',
    score: 1.5,
    max_score: 2,
  },
  score: 1.5,
  max_score: 2,
  percent: 75,
  duration_sec: 185,
  items: [
    {
      question: single,
      given: { option_ids: ['a1'] },
      points: 1,
      correct: { option_ids: ['a1'] },
      explanation: 'Os lunatum — Oysimon suyak (Kaft usti).',
      structure_code: null,
    },
    {
      question: match,
      given: { pairs: [{ left: 'p1', right: 'r2' }] },
      points: 0.5,
      correct: {
        pairs: [
          { left: 'p1', right: 'r2' },
          { left: 'p2', right: 'r1' },
        ],
      },
      explanation: null,
      structure_code: null,
    },
  ],
};

beforeEach(() => {
  act(() => {
    useAuthStore.setState({ accessToken: null, user: null, status: 'unknown' });
  });
  setLocale('uz');
});

describe('answer helpers', () => {
  it('handles single, multi and match answers', () => {
    expect(chooseOption(single, { option_ids: ['a2'] }, 'a1')).toEqual({ option_ids: ['a1'] });
    const multi = { ...single, type: 'multi' as const };
    expect(chooseOption(multi, { option_ids: ['a2'] }, 'a1')).toEqual({ option_ids: ['a2', 'a1'] });
    expect(chooseOption(multi, { option_ids: ['a1'] }, 'a1')).toEqual({ option_ids: [] });
    // a right item is used once; '' clears
    const paired = setPair({ pairs: [{ left: 'p1', right: 'r1' }] }, 'p2', 'r1');
    expect(paired).toEqual({ pairs: [{ left: 'p2', right: 'r1' }] });
    expect(setPair(paired, 'p2', '')).toEqual({ pairs: [] });
    expect(isAnswered(match, { pairs: [] })).toBe(false);
    expect(isAnswered(single, { option_ids: ['a1'] })).toBe(true);
  });

  it('counts down and formats the clock', () => {
    const now = Date.parse('2026-12-12T10:00:00Z');
    expect(secondsLeft('2026-12-12T10:01:05Z', now)).toBe(65);
    expect(secondsLeft('2026-12-12T09:59:00Z', now)).toBe(0);
    expect(secondsLeft(null, now)).toBeNull();
    expect(formatClock(65)).toBe('01:05');
  });
});

describe('quiz pages', () => {
  it('sends guests to the login page', async () => {
    routeApi(null, () => undefined);
    renderRoute('/app/quiz');
    expect(await screen.findByRole('heading', { name: 'Kirish' })).toBeInTheDocument();
  });

  it('lists quizzes and starts an attempt', async () => {
    const calls = routeApi(testUser(), (key) => {
      if (key === 'GET /quizzes') return json([attempt().quiz]);
      if (key === 'POST /quiz/attempts') return json(attempt(), 201);
      if (key === 'GET /quiz/attempts/att1') return json(attempt());
      return undefined;
    });
    renderRoute('/app/quiz');
    await userEvent.click(await screen.findByRole('button', { name: 'Boshlash' }));
    expect(await screen.findByText(single.prompt)).toBeInTheDocument();
    expect(calls.find((c) => c.path === '/quiz/attempts')?.body).toEqual({ quiz_id: 'quiz1' });
  });

  it('shows due review questions and starts a review attempt', async () => {
    const review = attempt({
      quiz: { ...attempt().quiz, code: 'review', title: 'Takrorlash', time_limit_sec: null },
      deadline_at: null,
    });
    const calls = routeApi(testUser(), (key) => {
      if (key === 'GET /quizzes') return json([attempt().quiz]);
      if (key === 'GET /quiz/review')
        return json({ due: 3, total: 5, boxes: [3, 2, 0, 0, 0], next_due_at: null });
      if (key === 'POST /quiz/review') return json(review, 201);
      if (key === 'GET /quiz/attempts/att1') return json(review);
      return undefined;
    });
    renderRoute('/app/quiz');
    expect(await screen.findByText('Takrorlash vaqti kelgan savollar: 3 ta.')).toBeInTheDocument();
    const stages = screen.getByRole('list', { name: 'Bosqichlar boʻyicha savollar' });
    expect(stages).toHaveTextContent('1-bosqich3');
    expect(stages).toHaveTextContent('2-bosqich2');
    await userEvent.click(screen.getByRole('button', { name: 'Takrorlashni boshlash' }));
    expect(await screen.findByText(single.prompt)).toBeInTheDocument();
    expect(screen.queryByRole('timer')).not.toBeInTheDocument();
    expect(calls.some((c) => c.method === 'POST' && c.path === '/quiz/review')).toBe(true);
  });

  it('explains review when nothing is due', async () => {
    routeApi(testUser(), (key) => {
      if (key === 'GET /quizzes') return json([]);
      if (key === 'GET /quiz/review')
        return json({ due: 0, total: 0, boxes: [0, 0, 0, 0, 0], next_due_at: null });
      return undefined;
    });
    renderRoute('/app/quiz');
    expect(await screen.findByText(/1, 3, 7, 14 kundan keyin/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Takrorlashni boshlash' })).not.toBeInTheDocument();
  });

  it('saves answers, shows the timer and submits', async () => {
    const calls = routeApi(testUser(), (key) => {
      if (key === 'GET /quiz/attempts/att1') return json(attempt());
      if (key.startsWith('PUT /quiz/attempts/att1/answers/'))
        return new Response(null, { status: 204 });
      if (key === 'POST /quiz/attempts/att1/submit') return json(result);
      if (key === 'GET /quiz/attempts/att1/result') return json(result);
      return undefined;
    });
    renderRoute('/app/quiz/att1');
    expect(await screen.findByRole('timer')).toHaveTextContent(/0[45]:\d\d/);
    expect(screen.getByText('Tekshirilmagan savol')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('radio', { name: 'Os lunatum' }));
    await waitFor(() => {
      expect(calls.some((c) => c.method === 'PUT' && c.path.endsWith('/q1'))).toBe(true);
    });
    expect(calls.find((c) => c.method === 'PUT')?.body).toEqual({ option_ids: ['a1'] });
    expect(screen.getByRole('button', { name: 'Savol 1, javob berilgan' })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Keyingi savol' }));
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: /Os lunatum/ }),
      'Oysimon suyak',
    );
    await waitFor(() => {
      expect(calls.find((c) => c.path.endsWith('/q2'))?.body).toEqual({
        pairs: [{ left: 'p1', right: 'r2' }],
      });
    });

    await userEvent.click(screen.getAllByRole('button', { name: 'Yakunlash' })[0] as HTMLElement);
    expect(await screen.findByText('75%')).toBeInTheDocument();
    expect(screen.getByText('1.5 / 2')).toBeInTheDocument();
    expect(screen.getByText('03:05')).toBeInTheDocument();
    expect(screen.getByText('Qisman')).toBeInTheDocument();
    expect(screen.getByText(/Os hamatum — Ilmoqsimon suyak/)).toBeInTheDocument();
  });

  it('submits automatically when the time is up', async () => {
    const expired = attempt({ deadline_at: new Date(Date.now() - 1000).toISOString() });
    const calls = routeApi(testUser(), (key) => {
      if (key === 'GET /quiz/attempts/att1') return json(expired);
      if (key === 'POST /quiz/attempts/att1/submit') return json(result);
      if (key === 'GET /quiz/attempts/att1/result') return json(result);
      return undefined;
    });
    renderRoute('/app/quiz/att1');
    expect(await screen.findByText('75%')).toBeInTheDocument();
    expect(calls.some((c) => c.method === 'POST' && c.path.endsWith('/submit'))).toBe(true);
  });
});

import { act, renderHook, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';

import { useAuthStore } from '@/features/auth/store';
import { useViewTracking } from '@/features/explorer/useViewTracking';
import { setLocale } from '@/lib/i18n';
import { renderRoute } from '@/test/render';
import { json, routeApi, testUser } from '@/test/session';

import type { ProgressSummary } from './api';

const summary: ProgressSummary = {
  overall_mastery: 0.61,
  structures_viewed: 27,
  structures_total: 63,
  quizzes_taken: 6,
  avg_score: 74.2,
  time_spent_sec: 12_660,
  weekly_time: Array.from({ length: 7 }, (_, i) => ({
    date: `2026-12-${String(i + 6).padStart(2, '0')}`,
    seconds: i * 600,
  })),
  groups: [
    { group: 'carpus', name: 'Kaft usti', mastery: 0.38 },
    { group: 'arm', name: 'Yelka', mastery: 0.85 },
  ],
  recent_attempts: [
    {
      id: 'att1',
      quiz_id: 'quiz1',
      quiz_title: 'Kaft usti suyaklari',
      started_at: '2026-12-08T10:00:00Z',
      submitted_at: '2026-12-08T10:06:00Z',
      status: 'submitted',
      score: 4,
      max_score: 10,
    },
  ],
  recommendations: [
    {
      kind: 'review_group',
      title: 'Kaft usti: 38% — takrorlash testini boshlang',
      target: '0190a1b2-0000-7000-8000-00000000abcd',
    },
    {
      kind: 'explore_model',
      title: '3D modelda yana 36 ta suyakni oʻrganing',
      target: 'upper_limb',
    },
  ],
};

beforeEach(() => {
  act(() => {
    useAuthStore.setState({ accessToken: null, user: null, status: 'unknown' });
  });
  setLocale('uz');
});

describe('dashboard', () => {
  it('shows progress, groups, recommendations and bookmarks', async () => {
    routeApi(testUser(), (key) => {
      if (key === 'GET /progress/summary') return json(summary);
      if (key === 'GET /bookmarks')
        return json([
          { id: 's1', code: 'bone.humerus', names: { latin: 'Humerus', uz: 'Yelka suyagi' } },
        ]);
      return undefined;
    });
    renderRoute('/app');
    expect(
      await screen.findByRole('heading', { name: 'Xush kelibsiz, Dilnoza' }),
    ).toBeInTheDocument();
    expect(screen.getByText('61%')).toBeInTheDocument();
    expect(screen.getByText('27 / 63')).toBeInTheDocument();
    expect(screen.getByText('6 · oʻrtacha 74%')).toBeInTheDocument();
    expect(screen.getByText('3 s 31 d')).toBeInTheDocument();
    expect(screen.getByText('38%')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Kaft usti: 38%/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /36 ta suyakni/ })).toHaveAttribute(
      'href',
      '/explorer',
    );
    expect(screen.getByRole('link', { name: 'Kaft usti suyaklari' })).toHaveAttribute(
      'href',
      '/app/quiz/att1/result',
    );
    expect(await screen.findByText('Yelka suyagi')).toBeInTheDocument();
    expect(screen.getByRole('table')).toHaveTextContent('2026-12-12');
  });

  it('shows questions due for review and starts a review from the dashboard', async () => {
    const calls = routeApi(testUser(), (key) => {
      if (key === 'GET /progress/summary') return json(summary);
      if (key === 'GET /bookmarks') return json([]);
      if (key === 'GET /quiz/review')
        return json({ due: 4, total: 4, boxes: [4, 0, 0, 0, 0], next_due_at: null });
      if (key === 'POST /quiz/review') return json({ status: 409, code: 'REVIEW_EMPTY' }, 409);
      return undefined;
    });
    renderRoute('/app');
    expect(await screen.findByText('Takrorlash vaqti kelgan savollar: 4 ta.')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Takrorlashni boshlash' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(calls.some((c) => c.method === 'POST' && c.path === '/quiz/review')).toBe(true);
  });
});

describe('view tracking', () => {
  it('reports the time a structure stayed selected', async () => {
    const calls = routeApi(testUser(), () => new Response(null, { status: 204 }));
    act(() => {
      useAuthStore.setState({ accessToken: 'tok', user: testUser(), status: 'authenticated' });
    });
    let t = 0;
    const clock = () => t;
    const { rerender, unmount } = renderHook(({ id }) => useViewTracking(id, clock), {
      initialProps: { id: 's1' as string | null },
    });
    t = 12_400;
    rerender({ id: 's2' });
    t = 15_000;
    unmount();
    await waitFor(() => expect(calls.filter((c) => c.path === '/progress/views')).toHaveLength(2));
    expect(calls.map((c) => c.body)).toEqual([
      { items: [{ structure_id: 's1', seconds: 12 }] },
      { items: [{ structure_id: 's2', seconds: 3 }] },
    ]);
  });
});

describe('admin', () => {
  it('is forbidden for students', async () => {
    routeApi(testUser(), () => undefined);
    renderRoute('/admin');
    expect(await screen.findByRole('alert')).toHaveTextContent('ruxsatingiz yoʻq');
  });

  it('approves queue items and explains the four-eyes rule', async () => {
    let approvals = 0;
    const calls = routeApi(testUser(['content_reviewer']), (key) => {
      if (key === 'GET /admin/review-queue')
        return json({
          items: [
            {
              entity_type: 'question',
              entity_id: 'q1',
              title: 'Os lunatum?',
              locale: null,
              status: 'in_review',
              submitted_by: null,
              submitted_at: '2026-12-12T10:00:00Z',
            },
          ],
          total: 1,
        });
      if (key === 'POST /admin/workflow/question/q1/approve') {
        approvals += 1;
        return approvals === 1
          ? json({ status: 403, code: 'FOUR_EYES', detail: 'own' }, 403)
          : json({ status: 'approved' });
      }
      return undefined;
    });
    renderRoute('/admin');
    expect(await screen.findByRole('tab', { name: 'Navbat' })).toHaveAttribute(
      'aria-selected',
      'true',
    );
    expect(screen.queryByRole('tab', { name: 'Audit log' })).not.toBeInTheDocument();
    await userEvent.click(await screen.findByRole('button', { name: 'Tasdiqlash' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('four-eyes');
    await userEvent.click(screen.getByRole('button', { name: 'Tasdiqlash' }));
    await waitFor(() => expect(approvals).toBe(2));
    expect(calls.filter((c) => c.path === '/admin/review-queue').length).toBeGreaterThan(1);
  });
});

describe('settings', () => {
  it('deletes the account only after password and confirmation', async () => {
    const calls = routeApi(testUser(), (key, body) => {
      if (key === 'DELETE /me') {
        return (body as { password: string }).password === 'right password'
          ? new Response(null, { status: 204 })
          : json({ status: 403, code: 'INVALID_PASSWORD' }, 403);
      }
      return undefined;
    });
    renderRoute('/app/settings');
    const button = await screen.findByRole('button', { name: 'Hisobni oʻchirish' });
    expect(button).toBeDisabled();
    await userEvent.type(screen.getByLabelText('Parol'), 'wrong');
    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(button);
    expect(await screen.findByRole('alert')).toHaveTextContent('Parol notoʻgʻri');
    await userEvent.clear(screen.getByLabelText('Parol'));
    await userEvent.type(screen.getByLabelText('Parol'), 'right password');
    await userEvent.click(button);
    await waitFor(() => expect(useAuthStore.getState().status).toBe('anonymous'));
    expect(calls.filter((c) => c.method === 'DELETE')).toHaveLength(2);
  });
});

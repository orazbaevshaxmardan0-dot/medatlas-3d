import { act, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';

import { useAuthStore } from '@/features/auth/store';
import { setLocale } from '@/lib/i18n';
import { renderRoute } from '@/test/render';
import { json, routeApi, testUser } from '@/test/session';

import type { AdminQuestion } from './api';

beforeEach(() => {
  act(() => {
    useAuthStore.setState({ accessToken: null, user: null, status: 'unknown' });
  });
  setLocale('uz');
});

const empty = { items: [], total: 0 };
const structures = {
  items: [
    {
      id: 's1',
      code: 'bone.lunate',
      latin_name: 'Os lunatum',
      side: 'none',
      region: 'upper_limb',
      group: 'carpus',
      is_demo: false,
      translations: [{ locale: 'uz', name: 'Yarim oysimon suyak', status: 'draft' }],
    },
  ],
  total: 1,
};
const usedQuestion: AdminQuestion = {
  id: 'q1',
  type: 'single',
  structure_id: null,
  structure_code: null,
  difficulty: 2,
  prompt: { uz: 'Qaysi suyak?', en: 'Which bone?' },
  explanation: null,
  answers: [
    { id: 'a1', content: { uz: 'Birinchi', en: 'First' }, is_correct: true },
    { id: 'a2', content: { uz: 'Ikkinchi', en: 'Second' }, is_correct: false },
  ],
  match_pairs: null,
  status: 'approved',
  is_demo: false,
  version: 1,
  updated_by: null,
};

describe('admin content tabs', () => {
  it('creates a single-choice question with uz/en texts', async () => {
    const calls = routeApi(testUser(['content_reviewer']), (key) => {
      if (key.startsWith('GET /admin/review-queue')) return json(empty);
      if (key.startsWith('GET /admin/questions')) return json(empty);
      if (key.startsWith('GET /admin/structures')) return json(structures);
      if (key === 'POST /admin/questions') return json(usedQuestion, 201);
      return undefined;
    });
    renderRoute('/admin');
    await userEvent.click(await screen.findByRole('tab', { name: 'Savollar' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Yangi savol' }));
    const form = await screen.findByRole('form', { name: 'Savol muharriri' });
    const prompt = within(form).getByRole('group', { name: 'Savol matni' });
    await userEvent.type(within(prompt).getByLabelText('uz'), 'Qaysi suyak?');
    await userEvent.type(within(prompt).getByLabelText('en'), 'Which bone?');
    for (const n of [1, 2]) {
      const group = within(form).getByRole('group', { name: `${n}-javob` });
      await userEvent.type(within(group).getByLabelText('uz'), `Javob ${n}`);
      await userEvent.type(within(group).getByLabelText('en'), `Answer ${n}`);
    }
    await userEvent.click(within(form).getAllByLabelText('Toʻgʻri').at(1) as HTMLElement);
    await userEvent.click(within(form).getByRole('button', { name: 'Saqlash' }));
    await waitFor(() => expect(calls.some((c) => c.path === '/admin/questions')).toBe(true));
    const body = calls.find((c) => c.method === 'POST' && c.path === '/admin/questions')?.body as {
      type: string;
      explanation: unknown;
      answers: { content: { uz: string }; is_correct: boolean }[];
    };
    expect(body.type).toBe('single');
    expect(body.explanation).toBeNull();
    expect(body.answers.map((a) => [a.content.uz, a.is_correct])).toEqual([
      ['Javob 1', false],
      ['Javob 2', true],
    ]);
  });

  it('explains why the correct answer of a used question cannot change', async () => {
    routeApi(testUser(['content_reviewer']), (key) => {
      if (key.startsWith('GET /admin/review-queue')) return json(empty);
      if (key.startsWith('GET /admin/questions')) return json({ items: [usedQuestion], total: 1 });
      if (key.startsWith('GET /admin/structures')) return json(structures);
      if (key === 'PUT /admin/questions/q1')
        return json({ status: 409, code: 'QUESTION_IN_USE', detail: 'in use' }, 409);
      return undefined;
    });
    renderRoute('/admin');
    await userEvent.click(await screen.findByRole('tab', { name: 'Savollar' }));
    await userEvent.selectOptions(
      await screen.findByRole('combobox', { name: /Holat/ }),
      'approved',
    );
    await userEvent.click(await screen.findByRole('button', { name: 'Tahrirlash' }));
    const form = await screen.findByRole('form', { name: 'Savol muharriri' });
    await userEvent.click(within(form).getAllByLabelText('Toʻgʻri').at(1) as HTMLElement);
    await userEvent.click(within(form).getByRole('button', { name: 'Saqlash' }));
    expect(await within(form).findByRole('alert')).toHaveTextContent('arxivlab');
  });

  it('adds a reference and shows re-index results to admins only', async () => {
    const calls = routeApi(testUser(['admin']), (key) => {
      if (key.startsWith('GET /admin/review-queue')) return json(empty);
      if (key.startsWith('GET /admin/references')) return json(empty);
      if (key === 'POST /admin/references') return json({ id: 'r1' }, 201);
      if (key === 'GET /admin/knowledge')
        return json({
          documents: 42,
          chunks: 137,
          last_indexed_at: '2026-12-14T10:00:00Z',
          embedding_model: 'voyage:voyage-4:1024',
          sources: ['Anatomy of the Human Body'],
        });
      if (key === 'POST /admin/knowledge/reindex')
        return json({ documents: 42, embedded: 1, unchanged: 41, chunks: 3, new_links: 0 });
      return undefined;
    });
    renderRoute('/admin');
    await userEvent.click(await screen.findByRole('tab', { name: 'Manbalar' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Yangi manba' }));
    const form = await screen.findByRole('form', { name: 'Manba' });
    await userEvent.type(within(form).getByLabelText('Nomi'), 'Anatomy atlas');
    await userEvent.type(within(form).getByLabelText('Yil'), '2020');
    await userEvent.click(within(form).getByLabelText('Ochiq litsenziya'));
    await userEvent.click(within(form).getByRole('button', { name: 'Saqlash' }));
    await waitFor(() =>
      expect(
        calls.find((c) => c.path === '/admin/references' && c.method === 'POST')?.body,
      ).toMatchObject({
        title: 'Anatomy atlas',
        year: 2020,
        is_open_license: true,
        url: null,
      }),
    );

    await userEvent.click(screen.getByRole('tab', { name: 'Bilimlar bazasi' }));
    expect(await screen.findByText('137')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Qayta indekslash' }));
    expect(await screen.findByRole('status')).toHaveTextContent('1 ta hujjat yangilandi');
  });

  it('lets reviewers triage pilot feedback; only admins export CSV', async () => {
    const page = {
      items: [
        {
          id: 'f1',
          category: 'idea',
          rating: 4,
          message: 'Mushaklar ham kerak',
          page: '/explorer',
          locale: 'uz',
          status: 'open',
          created_at: '2026-12-14T10:00:00Z',
        },
      ],
      total: 1,
      summary: { total: 1, open: 1, rated: 1, average_rating: 4, by_category: { idea: 1 } },
    };
    const calls = routeApi(testUser(['content_reviewer']), (key) => {
      if (key.startsWith('GET /admin/review-queue')) return json(empty);
      if (key.startsWith('GET /admin/product-feedback')) return json(page);
      if (key === 'PATCH /admin/product-feedback/f1')
        return json({ ...page.items[0], status: 'resolved' });
      return undefined;
    });
    renderRoute('/admin');
    await userEvent.click(await screen.findByRole('tab', { name: 'Pilot fikrlari' }));
    expect(await screen.findByText('Mushaklar ham kerak')).toBeInTheDocument();
    expect(screen.getByText(/oʻrtacha baho 4/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'CSV yuklab olish' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Hal qilindi' }));
    await waitFor(() =>
      expect(calls.find((c) => c.method === 'PATCH')?.body).toEqual({ status: 'resolved' }),
    );
  });
});

describe('profile and pilot feedback', () => {
  it('saves the profile and switches the interface language', async () => {
    const calls = routeApi(testUser(), (key, body) => {
      if (key === 'PATCH /me') return json({ ...testUser(), ...(body as object) });
      return undefined;
    });
    renderRoute('/app/settings');
    const name = await screen.findByLabelText('Ism va familiya');
    await userEvent.clear(name);
    await userEvent.type(name, 'Dilnoza K.');
    await userEvent.selectOptions(screen.getByLabelText('Kurs'), '2');
    await userEvent.type(screen.getByLabelText('Fakultet'), 'Davolash');
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Til' }), 'en');
    await userEvent.click(screen.getByRole('button', { name: 'Profilni saqlash' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Saved.');
    expect(calls.find((c) => c.method === 'PATCH')?.body).toEqual({
      full_name: 'Dilnoza K.',
      locale: 'en',
      course_year: 2,
      faculty: 'Davolash',
    });
    expect(useAuthStore.getState().user?.full_name).toBe('Dilnoza K.');
  });

  it('sends feedback with the route path only', async () => {
    const calls = routeApi(testUser(), (key) => {
      if (key === 'POST /feedback/product') return new Response(null, { status: 201 });
      if (key.startsWith('GET /progress')) return json({}, 200);
      return undefined;
    });
    renderRoute('/app/settings?tab=x#token=secret');
    await userEvent.click(await screen.findByRole('button', { name: 'Fikr bildirish' }));
    const dialog = await screen.findByRole('dialog', { name: 'Pilot: fikringiz' });
    expect(within(dialog).getByLabelText('Mavzu')).toHaveFocus();
    await userEvent.selectOptions(within(dialog).getByLabelText('Mavzu'), 'bug');
    await userEvent.click(within(dialog).getByRole('button', { name: '4 yulduz' }));
    await userEvent.type(within(dialog).getByLabelText('Xabar'), 'Model sekin yuklandi');
    await userEvent.click(within(dialog).getByRole('button', { name: 'Yuborish' }));
    expect(await within(dialog).findByRole('status')).toHaveTextContent('Rahmat');
    expect(calls.find((c) => c.path === '/feedback/product')?.body).toEqual({
      category: 'bug',
      rating: 4,
      message: 'Model sekin yuklandi',
      page: '/app/settings',
    });
    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Fikr bildirish' })).toHaveFocus();
  });
});

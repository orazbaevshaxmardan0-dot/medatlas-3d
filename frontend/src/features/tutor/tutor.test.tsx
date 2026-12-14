import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { useAuthStore } from '@/features/auth/store';
import { createSseParser } from '@/lib/api';
import { setLocale } from '@/lib/i18n';

import { applyEvent, type ChatMessage } from './chat';
import { TutorPanel } from './TutorPanel';

const baseUser = {
  id: '0190a1b2-0000-7000-8000-000000000001',
  full_name: 'Test Student',
  email: 'student@example.com',
  locale: 'uz' as const,
  roles: ['student' as const],
  email_verified: true,
  is_active: true,
  course_year: null,
  faculty: null,
  onboarding_completed: false,
  created_at: '2026-12-10T00:00:00Z',
};

const citation = {
  index: 1,
  reference: {
    id: 'r1',
    title: 'Anatomy of the Human Body',
    authors: 'Henry Gray',
    year: 1918,
    edition: '20th',
    url: null,
    license: 'Public domain (US)',
  },
  structure_id: 's1',
  snippet: 'The pisiform bone may be known by its small size.',
  review_status: 'draft' as const,
};

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': status >= 400 ? 'application/problem+json' : 'application/json' },
  });

const frame = (event: string, data: unknown) =>
  `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

/** An SSE body delivered in awkward chunks (split inside frames). */
function sse(frames: string[]) {
  const text = frames.join('');
  const chunks = [text.slice(0, 7), text.slice(7, 60), text.slice(60)];
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const c of chunks) controller.enqueue(new TextEncoder().encode(c));
      controller.close();
    },
  });
  return new Response(stream, { status: 200, headers: { 'content-type': 'text/event-stream' } });
}

type Call = { path: string; init: RequestInit };
function route(handler: (path: string, init: RequestInit) => Response) {
  const calls: Call[] = [];
  vi.spyOn(globalThis, 'fetch').mockImplementation((input, init = {}) => {
    const path = new URL(String(input)).pathname.replace(/^\/api\/v1/, '');
    calls.push({ path, init });
    return Promise.resolve(handler(path, init));
  });
  return calls;
}

function renderPanel(structureId: string | null = 's1') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/explorer?model=upper_limb']}>
        <TutorPanel structureId={structureId} />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function login(verified = true) {
  act(() => {
    useAuthStore.setState({
      accessToken: 'tok',
      user: { ...baseUser, email_verified: verified },
      status: 'authenticated',
    });
  });
}

beforeEach(() => {
  act(() => {
    useAuthStore.setState({ accessToken: null, user: null, status: 'anonymous' });
  });
  setLocale('uz');
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe('SSE parsing', () => {
  it('joins frames split across chunks and keeps the rest buffered', () => {
    const parse = createSseParser();
    expect(parse('event: delta\ndata: {"te')).toEqual([]);
    expect(parse('xt":"Qoʻl"}\n\nevent: done\r\ndata: {}\r\n\r\nevent: x')).toEqual([
      { event: 'delta', data: { text: 'Qoʻl' } },
      { event: 'done', data: {} },
    ]);
    expect(parse('\ndata: plain\n\n')).toEqual([{ event: 'x', data: 'plain' }]);
  });

  it('applies events to the assistant message', () => {
    let m: ChatMessage = { key: 'a1', role: 'assistant', text: '', pending: true };
    m = applyEvent(m, { event: 'meta', data: { message_id: 'm1' } });
    m = applyEvent(m, { event: 'delta', data: { text: 'Hello ' } });
    m = applyEvent(m, { event: 'delta', data: { text: '[1]' } });
    m = applyEvent(m, { event: 'citations', data: { items: [citation] } });
    m = applyEvent(m, { event: 'done', data: { grounded: true, refusal: null } });
    expect(m).toMatchObject({ id: 'm1', text: 'Hello [1]', grounded: true, pending: false });
    const failed = applyEvent(m, { event: 'error', data: { code: 'AI_DECLINED' } });
    expect(failed).toMatchObject({ text: '', error: 'AI_DECLINED' });
  });
});

describe('TutorPanel', () => {
  it('asks guests to log in and unverified users to verify', () => {
    renderPanel();
    expect(screen.getByText(/tizimga kiring/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Kirish' })).toHaveAttribute(
      'href',
      `/login?next=${encodeURIComponent('/explorer?model=upper_limb')}`,
    );
    login(false);
    expect(screen.getByText(/emailingizni tasdiqlang/)).toBeInTheDocument();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
  });

  it('streams an answer with citations and sends feedback', async () => {
    login();
    const calls = route((path) => {
      if (path === '/ai/quota') return json({ limit: 20, used: 0, resets_at: '2026-12-11T00:00Z' });
      if (path === '/ai/conversations') {
        return json(
          { id: 'c1', title: '', structure_id: 's1', level: 'basic', created_at: '' },
          201,
        );
      }
      if (path === '/ai/conversations/c1/messages') {
        return sse([
          frame('meta', { message_id: 'm1' }),
          frame('delta', { text: 'Noʻxatsimon suyak ' }),
          frame('delta', { text: 'uchburchak suyak bilan birikadi [1].' }),
          frame('citations', { items: [citation] }),
          frame('done', { grounded: true, refusal: null }),
        ]);
      }
      if (path === '/ai/messages/m1/feedback') return new Response(null, { status: 204 });
      return json({ status: 404 }, 404);
    });
    renderPanel();
    expect(await screen.findByText('Bugun: 0/20')).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByRole('combobox'), 'basic');
    await userEvent.type(screen.getByRole('textbox'), 'Noʻxatsimon suyak nima bilan birikadi?');
    await userEvent.click(screen.getByRole('button', { name: 'Yuborish' }));

    expect(
      await screen.findByText('Noʻxatsimon suyak uchburchak suyak bilan birikadi [1].'),
    ).toBeInTheDocument();
    expect(screen.getByText(/\[1\] Anatomy of the Human Body \(1918\)/)).toBeInTheDocument();
    expect(screen.getByText('tekshirilmagan')).toBeInTheDocument();
    // Level is fixed once the conversation exists.
    expect(screen.getByRole('combobox')).toBeDisabled();

    const create = calls.find((c) => c.path === '/ai/conversations');
    expect(JSON.parse(String(create?.init.body))).toEqual({ structure_id: 's1', level: 'basic' });
    const ask = calls.find((c) => c.path === '/ai/conversations/c1/messages');
    expect(JSON.parse(String(ask?.init.body))).toEqual({
      content: 'Noʻxatsimon suyak nima bilan birikadi?',
      structure_id: 's1',
      locale: 'uz',
    });
    expect((ask?.init.headers as Record<string, string>).Authorization).toBe('Bearer tok');

    await userEvent.click(screen.getByRole('button', { name: 'Foydali javob' }));
    await waitFor(() => {
      expect(calls.some((c) => c.path === '/ai/messages/m1/feedback')).toBe(true);
    });
    expect(screen.getByRole('button', { name: 'Foydali javob' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });

  it('shows refusals as plain text without feedback buttons', async () => {
    login();
    route((path) => {
      if (path === '/ai/quota') return json({ limit: 20, used: 1, resets_at: '' });
      if (path === '/ai/conversations') return json({ id: 'c1' }, 201);
      return sse([
        frame('meta', { message_id: 'm2' }),
        frame('delta', { text: 'Men taʼlim yordamchisiman.' }),
        frame('done', { grounded: null, refusal: 'clinical' }),
      ]);
    });
    renderPanel(null);
    await userEvent.type(screen.getByRole('textbox'), 'Bilagim ogʻriyapti{Enter}');
    expect(await screen.findByText('Men taʼlim yordamchisiman.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Foydali javob' })).not.toBeInTheDocument();
  });

  it('explains quota and provider errors', async () => {
    login();
    let ask = 0;
    route((path) => {
      if (path === '/ai/quota') return json({ limit: 20, used: 19, resets_at: '' });
      if (path === '/ai/conversations') return json({ id: 'c1' }, 201);
      ask += 1;
      return ask === 1
        ? sse([frame('meta', { message_id: 'm3' }), frame('error', { code: 'AI_UNAVAILABLE' })])
        : json({ status: 429, code: 'AI_QUOTA_EXCEEDED' }, 429);
    });
    renderPanel();
    await userEvent.type(screen.getByRole('textbox'), 'Femur{Enter}');
    expect(await screen.findByText(/Limitingiz sarflanmadi/)).toBeInTheDocument();
    await userEvent.type(screen.getByRole('textbox'), 'Tibia{Enter}');
    expect(await screen.findByText(/limiti tugadi/)).toBeInTheDocument();
    expect(screen.getAllByRole('alert')).toHaveLength(2);
  });
});

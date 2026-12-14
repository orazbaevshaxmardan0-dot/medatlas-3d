import { useQuery, useQueryClient } from '@tanstack/react-query';
import { type FormEvent, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router';

import { Button } from '@/components/ui/button';
import { useAuthStore } from '@/features/auth/store';
import { ApiError } from '@/lib/api';

import { askTutor, createConversation, getQuota, type Level, sendFeedback } from './api';
import { applyEvent, type ChatMessage } from './chat';

const MAX_CHARS = 2000;

function errorCode(err: unknown): string {
  if (err instanceof ApiError) return err.code ?? `HTTP_${String(err.status)}`;
  return 'NETWORK';
}

export function TutorPanel({ structureId }: { structureId: string | null }) {
  const { t, i18n } = useTranslation();
  const location = useLocation();
  const user = useAuthStore((s) => s.user);
  const status = useAuthStore((s) => s.status);
  const queryClient = useQueryClient();

  const [level, setLevel] = useState<Level>('intermediate');
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const counter = useRef(0);

  const verified = Boolean(user?.email_verified);
  const quota = useQuery({
    queryKey: ['ai-quota', user?.id],
    queryFn: getQuota,
    enabled: status === 'authenticated' && verified,
  });

  if (status !== 'authenticated') {
    const next = encodeURIComponent(location.pathname + location.search);
    return (
      <TutorFrame>
        <p className="text-sm text-text-muted">
          {t('tutor.loginPrompt')}{' '}
          <Link to={`/login?next=${next}`} className="font-semibold text-accent underline">
            {t('auth.login.submit')}
          </Link>
        </p>
      </TutorFrame>
    );
  }
  if (!verified) {
    return (
      <TutorFrame>
        <p className="text-sm text-text-muted">{t('tutor.verifyPrompt')}</p>
      </TutorFrame>
    );
  }

  const update = (key: string, fn: (m: ChatMessage) => ChatMessage) => {
    setMessages((list) => list.map((m) => (m.key === key ? fn(m) : m)));
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const content = draft.trim();
    if (!content || busy) return;
    counter.current += 1;
    const userKey = `u${String(counter.current)}`;
    const botKey = `a${String(counter.current)}`;
    setMessages((list) => [
      ...list,
      { key: userKey, role: 'user', text: content },
      { key: botKey, role: 'assistant', text: '', pending: true },
    ]);
    setDraft('');
    setBusy(true);
    try {
      let id = conversationId;
      if (!id) {
        id = (await createConversation(structureId, level)).id;
        setConversationId(id);
      }
      const locale = i18n.language.startsWith('en') ? 'en' : 'uz';
      await askTutor(id, { content, structure_id: structureId, locale }, (event) => {
        update(botKey, (m) => applyEvent(m, event));
      });
      update(botKey, (m) => ({ ...m, pending: false }));
    } catch (err) {
      update(botKey, (m) => ({ ...m, pending: false, error: errorCode(err) }));
    } finally {
      setBusy(false);
      void queryClient.invalidateQueries({ queryKey: ['ai-quota'] });
    }
  };

  const rate = async (m: ChatMessage, rating: 'up' | 'down') => {
    if (!m.id) return;
    update(m.key, (x) => ({ ...x, rated: rating }));
    try {
      await sendFeedback(m.id, rating);
    } catch {
      update(m.key, (x) => ({ ...x, rated: undefined }));
    }
  };

  const restart = () => {
    setConversationId(null);
    setMessages([]);
  };

  const q = quota.data;
  const exhausted = q !== undefined && q.used >= q.limit;

  return (
    <TutorFrame>
      <div className="flex items-center justify-between gap-2 text-xs text-text-muted">
        <label className="flex items-center gap-1.5">
          {t('tutor.level')}
          <select
            value={level}
            disabled={conversationId !== null}
            onChange={(e) => {
              setLevel(e.target.value as Level);
            }}
            className="rounded border border-border bg-surface px-1.5 py-0.5 text-text"
          >
            {(['basic', 'intermediate', 'advanced'] as const).map((l) => (
              <option key={l} value={l}>
                {t(`tutor.levels.${l}`)}
              </option>
            ))}
          </select>
        </label>
        {q && <span>{t('tutor.quota', { used: q.used, limit: q.limit })}</span>}
      </div>

      <ol aria-live="polite" className="flex flex-col gap-3">
        {messages.map((m) =>
          m.role === 'user' ? (
            <li key={m.key} className="self-end rounded-lg bg-accent/15 px-3 py-2 text-sm">
              {m.text}
            </li>
          ) : (
            <AssistantMessage key={m.key} message={m} onRate={rate} />
          ),
        )}
      </ol>

      <form onSubmit={(e) => void submit(e)} className="flex flex-col gap-2">
        <label htmlFor="tutor-input" className="sr-only">
          {t('tutor.inputLabel')}
        </label>
        <textarea
          id="tutor-input"
          value={draft}
          maxLength={MAX_CHARS}
          rows={3}
          placeholder={t('tutor.placeholder')}
          onChange={(e) => {
            setDraft(e.target.value);
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
          className="w-full resize-none rounded-lg border border-border bg-surface p-2 text-sm"
        />
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-text-muted">
            {draft.length}/{MAX_CHARS}
          </span>
          <div className="flex gap-2">
            {messages.length > 0 && (
              <Button type="button" size="sm" variant="ghost" onClick={restart} disabled={busy}>
                {t('tutor.newChat')}
              </Button>
            )}
            <Button type="submit" size="sm" disabled={busy || exhausted || !draft.trim()}>
              {busy ? t('tutor.thinking') : t('tutor.send')}
            </Button>
          </div>
        </div>
      </form>
    </TutorFrame>
  );
}

function TutorFrame({ children }: { children: React.ReactNode }) {
  const { t } = useTranslation();
  return (
    <section
      aria-labelledby="tutor-title"
      className="flex flex-col gap-3 border-t border-border p-5"
    >
      <h2 id="tutor-title" className="font-display text-lg font-bold">
        {t('tutor.title')}
      </h2>
      <p className="text-xs text-text-muted">{t('tutor.disclaimer')}</p>
      {children}
    </section>
  );
}

function AssistantMessage({
  message: m,
  onRate,
}: {
  message: ChatMessage;
  onRate: (m: ChatMessage, rating: 'up' | 'down') => Promise<void>;
}) {
  const { t } = useTranslation();
  if (m.error) {
    return (
      <li role="alert" className="rounded-lg border border-danger/40 px-3 py-2 text-sm text-danger">
        {t(`tutor.errors.${m.error}`, { defaultValue: t('tutor.errors.generic') })}
      </li>
    );
  }
  return (
    <li className="flex flex-col gap-2 rounded-lg bg-surface-raised px-3 py-2 text-sm">
      <p className="whitespace-pre-wrap">
        {m.text ||
          (m.pending ? <span className="text-text-muted">{t('tutor.thinking')}</span> : null)}
      </p>
      {m.grounded === false && <p className="text-xs text-warning">{t('tutor.notGrounded')}</p>}
      {m.citations && m.citations.length > 0 && (
        <ol className="flex flex-col gap-1 border-t border-border pt-2 text-xs">
          {m.citations.map((c) => (
            <li key={c.index}>
              <details>
                <summary className="cursor-pointer">
                  [{c.index}] {c.reference.title}
                  {c.reference.year ? ` (${String(c.reference.year)})` : ''}
                  {c.review_status !== 'approved' && (
                    <span className="ml-1.5 rounded-full bg-warning/15 px-1.5 text-warning">
                      {t('tutor.unreviewedSource')}
                    </span>
                  )}
                </summary>
                <blockquote
                  lang="en"
                  className="mt-1 border-l-2 border-border pl-2 text-text-muted"
                >
                  {c.snippet}
                </blockquote>
              </details>
            </li>
          ))}
        </ol>
      )}
      {!m.pending && m.id && !m.refusal && (
        <div className="flex gap-1 text-xs">
          {(['up', 'down'] as const).map((r) => (
            <button
              key={r}
              type="button"
              aria-pressed={m.rated === r}
              aria-label={t(`tutor.rate.${r}`)}
              disabled={m.rated !== undefined}
              onClick={() => void onRate(m, r)}
              className="rounded border border-border px-1.5 py-0.5 aria-pressed:bg-accent/20 disabled:opacity-60"
            >
              {r === 'up' ? '👍' : '👎'}
            </button>
          ))}
        </div>
      )}
    </li>
  );
}

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';
import { type Role, useAuthStore } from '@/features/auth/store';
import { ApiError } from '@/lib/api';
import { cn } from '@/lib/utils';

import {
  type Action,
  type EntityType,
  getAudit,
  getFeedback,
  getQuestions,
  getQueue,
  getUsers,
  patchUser,
  resolveFeedback,
  transition,
} from './api';
import { KnowledgeTab, ModelsTab, PilotTab, ReferencesTab, StructuresTab } from './ContentTabs';
import { QuestionEditor } from './QuestionEditor';

type Tab =
  | 'queue'
  | 'questions'
  | 'structures'
  | 'references'
  | 'models'
  | 'knowledge'
  | 'feedback'
  | 'pilot'
  | 'users'
  | 'audit';

function errorText(err: unknown, t: (k: string) => string): string {
  if (err instanceof ApiError) {
    if (err.code === 'FOUR_EYES') return t('admin.fourEyes');
    if (err.code === 'INVALID_TRANSITION') return t('admin.invalidTransition');
    return err.message;
  }
  return t('common.loadError');
}

function useTransition() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (v: { type: EntityType; id: string; action: Action }) =>
      transition(v.type, v.id, v.action),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin'] }),
  });
}

function ReviewQueue() {
  const { t } = useTranslation();
  const queue = useQuery({ queryKey: ['admin', 'queue'], queryFn: getQueue });
  const act = useTransition();
  return (
    <section className="flex flex-col gap-3">
      {act.isError && (
        <p role="alert" className="text-sm text-danger">
          {errorText(act.error, t)}
        </p>
      )}
      {queue.data?.items.length === 0 && <p className="text-text-muted">{t('admin.queueEmpty')}</p>}
      <ul className="flex flex-col gap-2">
        {queue.data?.items.map((item) => (
          <li
            key={item.entity_id}
            className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface p-3"
          >
            <span className="rounded-full border border-border px-2 py-0.5 text-xs">
              {t(`admin.entity.${item.entity_type}`)}
              {item.locale ? ` · ${item.locale}` : ''}
            </span>
            <span className="flex-1 text-sm">{item.title}</span>
            <Button
              size="sm"
              onClick={() =>
                act.mutate({ type: item.entity_type, id: item.entity_id, action: 'approve' })
              }
            >
              {t('admin.approve')}
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() =>
                act.mutate({
                  type: item.entity_type,
                  id: item.entity_id,
                  action: 'request_changes',
                })
              }
            >
              {t('admin.requestChanges')}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Questions() {
  const { t, i18n } = useTranslation();
  const [status, setStatus] = useState('draft');
  const [page, setPage] = useState(1);
  const list = useQuery({
    queryKey: ['admin', 'questions', status, page],
    queryFn: () => getQuestions(status, page),
  });
  const act = useTransition();
  const [editing, setEditing] = useState<string | 'new' | null>(null);
  const key = i18n.language.startsWith('uz') ? 'uz' : 'en';
  const pages = Math.max(1, Math.ceil((list.data?.total ?? 0) / 20));
  return (
    <section className="flex flex-col gap-3">
      <label className="flex items-center gap-2 text-sm">
        {t('admin.status')}
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="h-9 rounded-md border border-border bg-bg px-2"
        >
          {['draft', 'in_review', 'changes_requested', 'approved', 'archived'].map((s) => (
            <option key={s} value={s}>
              {t(`admin.statuses.${s}`)}
            </option>
          ))}
        </select>
        <span className="text-text-muted">{t('admin.total', { n: list.data?.total ?? 0 })}</span>
      </label>
      {editing === 'new' ? (
        <QuestionEditor onDone={() => setEditing(null)} />
      ) : (
        <Button size="sm" className="self-start" onClick={() => setEditing('new')}>
          {t('admin.q.new')}
        </Button>
      )}
      {act.isError && (
        <p role="alert" className="text-sm text-danger">
          {errorText(act.error, t)}
        </p>
      )}
      <ul className="flex flex-col gap-2">
        {list.data?.items.map((q) => (
          <li key={q.id} className="rounded-md border border-border bg-surface p-3 text-sm">
            <p className="font-semibold">
              <span className="mr-2 text-xs text-accent uppercase">{q.type}</span>
              {q.prompt[key] ?? q.prompt.en}
            </p>
            {q.answers.length > 0 && (
              <ul className="mt-1 ml-4 list-disc text-text-muted">
                {q.answers.map((a) => (
                  <li key={a.id} className={a.is_correct ? 'text-success' : undefined}>
                    {a.content[key] ?? a.content.en} {a.is_correct ? '✓' : ''}
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-2 flex gap-2">
              {q.status !== 'archived' && (
                <Button
                  size="sm"
                  variant="secondary"
                  aria-expanded={editing === q.id}
                  onClick={() => setEditing(editing === q.id ? null : q.id)}
                >
                  {t('admin.edit')}
                </Button>
              )}
              {(q.status === 'draft' || q.status === 'changes_requested') && (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => act.mutate({ type: 'question', id: q.id, action: 'submit' })}
                >
                  {t('admin.submit')}
                </Button>
              )}
            </div>
            {editing === q.id && (
              <div className="mt-3">
                <QuestionEditor question={q} onDone={() => setEditing(null)} />
              </div>
            )}
          </li>
        ))}
      </ul>
      <div className="flex items-center gap-2 text-sm">
        <Button
          size="sm"
          variant="secondary"
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
        >
          ‹
        </Button>
        <span>
          {page} / {pages}
        </span>
        <Button
          size="sm"
          variant="secondary"
          disabled={page >= pages}
          onClick={() => setPage(page + 1)}
        >
          ›
        </Button>
      </div>
    </section>
  );
}

function Feedback() {
  const { t } = useTranslation();
  const client = useQueryClient();
  const list = useQuery({ queryKey: ['admin', 'feedback'], queryFn: () => getFeedback('open') });
  const resolve = useMutation({
    mutationFn: (v: { id: string; status: 'resolved' | 'rejected' }) =>
      resolveFeedback(v.id, v.status),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'feedback'] }),
  });
  return (
    <section className="flex flex-col gap-2">
      {list.data?.items.length === 0 && (
        <p className="text-text-muted">{t('admin.feedbackEmpty')}</p>
      )}
      {list.data?.items.map((f) => (
        <div
          key={f.id}
          className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface p-3"
        >
          <span className="rounded-full border border-border px-2 py-0.5 text-xs">
            {f.entity_type}
          </span>
          <span className="flex-1 text-sm">{f.comment}</span>
          <Button size="sm" onClick={() => resolve.mutate({ id: f.id, status: 'resolved' })}>
            {t('admin.resolve')}
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => resolve.mutate({ id: f.id, status: 'rejected' })}
          >
            {t('admin.reject')}
          </Button>
        </div>
      ))}
    </section>
  );
}

const ROLES: Role[] = ['student', 'teacher', 'content_reviewer', 'admin'];

function Users() {
  const { t } = useTranslation();
  const client = useQueryClient();
  const [q, setQ] = useState('');
  const list = useQuery({ queryKey: ['admin', 'users', q], queryFn: () => getUsers(q) });
  const patch = useMutation({
    mutationFn: ({ id, ...body }: { id: string; roles?: Role[]; is_active?: boolean }) =>
      patchUser(id, body),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'users'] }),
  });
  return (
    <section className="flex flex-col gap-3">
      <input
        type="search"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={t('admin.searchUsers')}
        aria-label={t('admin.searchUsers')}
        className="h-10 max-w-sm rounded-md border border-border bg-bg px-3"
      />
      {patch.isError && (
        <p role="alert" className="text-sm text-danger">
          {errorText(patch.error, t)}
        </p>
      )}
      <table className="w-full text-left text-sm">
        <thead className="text-text-muted">
          <tr>
            <th className="py-2">{t('auth.email')}</th>
            <th>{t('admin.roles')}</th>
            <th>{t('admin.active')}</th>
          </tr>
        </thead>
        <tbody>
          {list.data?.items.map((u) => (
            <tr key={u.id} className="border-t border-border">
              <td className="py-2">
                {u.full_name}
                <br />
                <span className="text-text-muted">{u.email}</span>
              </td>
              <td>
                <div className="flex flex-wrap gap-2">
                  {ROLES.map((r) => (
                    <label key={r} className="flex items-center gap-1">
                      <input
                        type="checkbox"
                        checked={u.roles.includes(r)}
                        onChange={(e) => {
                          const roles = e.target.checked
                            ? [...u.roles, r]
                            : u.roles.filter((x) => x !== r);
                          if (roles.length) patch.mutate({ id: u.id, roles });
                        }}
                      />
                      {r}
                    </label>
                  ))}
                </div>
              </td>
              <td>
                <input
                  type="checkbox"
                  aria-label={t('admin.active')}
                  checked={u.is_active}
                  onChange={(e) => patch.mutate({ id: u.id, is_active: e.target.checked })}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function Audit() {
  const { t } = useTranslation();
  const logs = useQuery({ queryKey: ['admin', 'audit'], queryFn: getAudit });
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-text-muted">
        <tr>
          <th className="py-2">{t('admin.when')}</th>
          <th>{t('admin.action')}</th>
          <th>{t('admin.entityCol')}</th>
        </tr>
      </thead>
      <tbody>
        {logs.data?.items.map((l) => (
          <tr key={l.id} className="border-t border-border">
            <td className="py-2 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
            <td className="font-mono">{l.action}</td>
            <td className="text-text-muted">
              {l.entity_type} {l.entity_id?.slice(0, 8)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** /admin — content review and administration (PRD E8). Lazy-loaded (SRS FE-06). */
export default function AdminPage() {
  const { t } = useTranslation();
  const roles = useAuthStore((s) => s.user?.roles ?? []);
  const isAdmin = roles.includes('admin');
  const [tab, setTab] = useState<Tab>('queue');
  const content: Tab[] = [
    'queue',
    'questions',
    'structures',
    'references',
    'models',
    'knowledge',
    'feedback',
    'pilot',
  ];
  const tabs: Tab[] = isAdmin ? [...content, 'users', 'audit'] : content;

  return (
    <main className="mx-auto flex max-w-[1100px] flex-col gap-6 px-6 py-8">
      <h1 className="font-display text-3xl font-extrabold">{t('admin.title')}</h1>
      <div role="tablist" aria-label={t('admin.title')} className="flex flex-wrap gap-1">
        {tabs.map((id) => (
          <button
            key={id}
            role="tab"
            type="button"
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={cn(
              'rounded-md px-3 py-2 text-sm font-semibold',
              tab === id ? 'bg-surface-raised text-text' : 'text-text-muted',
            )}
          >
            {t(`admin.tabs.${id}`)}
          </button>
        ))}
      </div>
      <div role="tabpanel">
        {tab === 'queue' && <ReviewQueue />}
        {tab === 'questions' && <Questions />}
        {tab === 'structures' && <StructuresTab />}
        {tab === 'references' && <ReferencesTab />}
        {tab === 'models' && <ModelsTab isAdmin={isAdmin} />}
        {tab === 'knowledge' && <KnowledgeTab isAdmin={isAdmin} />}
        {tab === 'feedback' && <Feedback />}
        {tab === 'pilot' && <PilotTab isAdmin={isAdmin} />}
        {tab === 'users' && isAdmin && <Users />}
        {tab === 'audit' && isAdmin && <Audit />}
      </div>
    </main>
  );
}

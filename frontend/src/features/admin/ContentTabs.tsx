/**
 * Admin tabs added in Phase 10: structures (US-801), references (US-804), 3D models (US-806),
 * knowledge base (US-807) and pilot feedback.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { type FormEvent, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';
import { ApiError, saveBlob } from '@/lib/api';

import {
  type AdminModel,
  type AdminStructure,
  deleteReference,
  exportProductFeedback,
  getKnowledge,
  getModels,
  getProductFeedback,
  getReferences,
  getStructureReferences,
  getStructures,
  patchStructure,
  putMapping,
  putStructureReferences,
  type Reference,
  type ReferenceWrite,
  reindexKnowledge,
  resolveProductFeedback,
  saveReference,
} from './api';

export const FIELD = 'h-9 rounded-md border border-border bg-bg px-2 text-sm';

export function ErrorLine({ error }: { error: unknown }) {
  const { t } = useTranslation();
  if (!error) return null;
  const known = ['REFERENCE_IN_USE', 'QUESTION_IN_USE', 'REINDEX_RUNNING', 'FOUR_EYES'];
  const text =
    error instanceof ApiError
      ? error.code && known.includes(error.code)
        ? t(`admin.errors.${error.code}`)
        : error.message
      : t('common.loadError');
  return (
    <p role="alert" className="text-sm text-danger">
      {text}
    </p>
  );
}

// ── structures

function StructureEditor({ s, onDone }: { s: AdminStructure; onDone: () => void }) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const [latin, setLatin] = useState(s.latin_name);
  const [group, setGroup] = useState(s.group);
  const [isDemo, setIsDemo] = useState(s.is_demo);
  const links = useQuery({
    queryKey: ['admin', 'structure-refs', s.id],
    queryFn: () => getStructureReferences(s.id),
  });
  const refs = useQuery({ queryKey: ['admin', 'references'], queryFn: () => getReferences() });
  const [adding, setAdding] = useState('');
  const save = useMutation({
    mutationFn: () => patchStructure(s.id, { latin_name: latin, group, is_demo: isDemo }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['admin', 'structures'] });
      onDone();
    },
  });
  const setLinks = useMutation({
    mutationFn: (items: { reference_id: string; pages: string | null }[]) =>
      putStructureReferences(s.id, items),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'structure-refs', s.id] }),
  });
  const current = links.data ?? [];
  return (
    <div className="mt-3 flex flex-col gap-3 border-t border-border pt-3">
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.latinName')}
          <input className={FIELD} value={latin} onChange={(e) => setLatin(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.group')}
          <input className={FIELD} value={group} onChange={(e) => setGroup(e.target.value)} />
        </label>
        <label className="flex items-center gap-2 self-end text-sm">
          <input type="checkbox" checked={isDemo} onChange={(e) => setIsDemo(e.target.checked)} />
          {t('admin.isDemo')}
        </label>
      </div>
      <div className="flex gap-2">
        <Button size="sm" disabled={save.isPending} onClick={() => save.mutate()}>
          {t('admin.save')}
        </Button>
        <Button size="sm" variant="secondary" onClick={onDone}>
          {t('admin.cancel')}
        </Button>
      </div>
      <ErrorLine error={save.error} />
      <h3 className="text-sm font-semibold">{t('admin.tabs.references')}</h3>
      <ul className="flex flex-col gap-1 text-sm">
        {current.map((r) => (
          <li key={r.reference_id} className="flex items-center gap-2">
            <span className="flex-1">
              {r.title}
              {r.pages ? ` · ${r.pages}` : ''}
            </span>
            <Button
              size="sm"
              variant="secondary"
              onClick={() =>
                setLinks.mutate(
                  current
                    .filter((x) => x.reference_id !== r.reference_id)
                    .map((x) => ({ reference_id: x.reference_id, pages: x.pages })),
                )
              }
            >
              {t('admin.remove')}
            </Button>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label={t('admin.addReference')}
          className={FIELD}
          value={adding}
          onChange={(e) => setAdding(e.target.value)}
        >
          <option value="">{t('admin.addReference')}</option>
          {refs.data?.items
            .filter((r) => !current.some((c) => c.reference_id === r.id))
            .map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
        </select>
        <Button
          size="sm"
          variant="secondary"
          disabled={!adding}
          onClick={() => {
            setLinks.mutate([
              ...current.map((x) => ({ reference_id: x.reference_id, pages: x.pages })),
              { reference_id: adding, pages: null },
            ]);
            setAdding('');
          }}
        >
          {t('admin.add')}
        </Button>
      </div>
      <ErrorLine error={setLinks.error} />
    </div>
  );
}

export function StructuresTab() {
  const { t } = useTranslation();
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<string | null>(null);
  const list = useQuery({
    queryKey: ['admin', 'structures', q, page],
    queryFn: () => getStructures(q, page),
  });
  const pages = Math.max(1, Math.ceil((list.data?.total ?? 0) / 20));
  return (
    <section className="flex flex-col gap-3">
      <input
        type="search"
        value={q}
        onChange={(e) => {
          setQ(e.target.value);
          setPage(1);
        }}
        placeholder={t('admin.searchStructures')}
        aria-label={t('admin.searchStructures')}
        className="h-10 max-w-sm rounded-md border border-border bg-bg px-3"
      />
      <ul className="flex flex-col gap-2">
        {list.data?.items.map((s) => (
          <li key={s.id} className="rounded-md border border-border bg-surface p-3 text-sm">
            <div className="flex flex-wrap items-center gap-3">
              <span className="font-semibold">{s.latin_name}</span>
              <span className="font-mono text-xs text-text-muted">{s.code}</span>
              <span className="text-text-muted">
                {s.translations.map((tr) => `${tr.locale}: ${tr.name}`).join(' · ')}
              </span>
              <span className="flex-1" />
              <Button
                size="sm"
                variant="secondary"
                aria-expanded={open === s.id}
                onClick={() => setOpen(open === s.id ? null : s.id)}
              >
                {t('admin.edit')}
              </Button>
            </div>
            {open === s.id && <StructureEditor s={s} onDone={() => setOpen(null)} />}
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

// ── references

const EMPTY_REF: ReferenceWrite = {
  title: '',
  authors: null,
  publisher: null,
  year: null,
  edition: null,
  url: null,
  license: null,
  is_open_license: false,
};

function ReferenceForm({
  initial,
  onDone,
}: {
  initial?: Reference | undefined;
  onDone: () => void;
}) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const [form, setForm] = useState<ReferenceWrite>(initial ?? EMPTY_REF);
  const save = useMutation({
    mutationFn: () => saveReference(form, initial?.id),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['admin', 'references'] });
      onDone();
    },
  });
  const text = (key: 'title' | 'authors' | 'publisher' | 'edition' | 'url' | 'license') => (
    <label className="flex flex-col gap-1 text-sm">
      {t(`admin.ref.${key}`)}
      <input
        className={FIELD}
        value={form[key] ?? ''}
        required={key === 'title'}
        type={key === 'url' ? 'url' : 'text'}
        onChange={(e) => setForm({ ...form, [key]: e.target.value || null })}
      />
    </label>
  );
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };
  return (
    <form
      onSubmit={submit}
      aria-label={t('admin.referenceForm')}
      className="flex flex-col gap-3 rounded-md border border-border bg-surface p-3"
    >
      <div className="grid gap-3 sm:grid-cols-2">
        {text('title')}
        {text('authors')}
        {text('publisher')}
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.ref.year')}
          <input
            className={FIELD}
            type="number"
            min={1500}
            max={2100}
            value={form.year ?? ''}
            onChange={(e) =>
              setForm({ ...form, year: e.target.value ? Number(e.target.value) : null })
            }
          />
        </label>
        {text('edition')}
        {text('url')}
        {text('license')}
        <label className="flex items-center gap-2 self-end text-sm">
          <input
            type="checkbox"
            checked={form.is_open_license}
            onChange={(e) => setForm({ ...form, is_open_license: e.target.checked })}
          />
          {t('admin.ref.openLicense')}
        </label>
      </div>
      <div className="flex gap-2">
        <Button size="sm" type="submit" disabled={save.isPending || !form.title.trim()}>
          {t('admin.save')}
        </Button>
        <Button size="sm" variant="secondary" type="button" onClick={onDone}>
          {t('admin.cancel')}
        </Button>
      </div>
      <ErrorLine error={save.error} />
    </form>
  );
}

export function ReferencesTab() {
  const { t } = useTranslation();
  const client = useQueryClient();
  const list = useQuery({ queryKey: ['admin', 'references'], queryFn: () => getReferences() });
  const [editing, setEditing] = useState<Reference | 'new' | null>(null);
  const remove = useMutation({
    mutationFn: deleteReference,
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'references'] }),
  });
  return (
    <section className="flex flex-col gap-3">
      {editing === null && (
        <Button size="sm" className="self-start" onClick={() => setEditing('new')}>
          {t('admin.newReference')}
        </Button>
      )}
      {editing !== null && (
        <ReferenceForm
          key={editing === 'new' ? 'new' : editing.id}
          initial={editing === 'new' ? undefined : editing}
          onDone={() => setEditing(null)}
        />
      )}
      <ErrorLine error={remove.error} />
      <ul className="flex flex-col gap-2">
        {list.data?.items.map((r) => (
          <li
            key={r.id}
            className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface p-3 text-sm"
          >
            <span className="flex-1">
              <span className="font-semibold">{r.title}</span>
              {r.year ? ` (${r.year})` : ''}
              <span className="block text-text-muted">
                {[r.license, t(`admin.statuses.${r.status}`)].filter(Boolean).join(' · ')} ·{' '}
                {t('admin.ref.usage', { s: r.structure_count, d: r.document_count })}
              </span>
            </span>
            <Button size="sm" variant="secondary" onClick={() => setEditing(r)}>
              {t('admin.edit')}
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={r.structure_count + r.document_count > 0}
              onClick={() => remove.mutate(r.id)}
            >
              {t('admin.delete')}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}

// ── 3D models

function ModelCard({ m, canEdit }: { m: AdminModel; canEdit: boolean }) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const structures = useQuery({
    queryKey: ['admin', 'structures', '', 'all'],
    queryFn: () => getStructures('', 1, 100),
    enabled: canEdit,
  });
  const map = useMutation({
    mutationFn: (v: { mesh: string; structure: string }) => putMapping(m.id, v.mesh, v.structure),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'models'] }),
  });
  const mb = (bytes: number) => `${(bytes / 1024 / 1024).toFixed(2)} MB`;
  return (
    <article className="flex flex-col gap-2 rounded-md border border-border bg-surface p-4 text-sm">
      <h3 className="font-display text-lg font-bold">
        {m.code} <span className="text-text-muted">v{m.version}</span>
        {m.is_current && <span className="ml-2 text-xs text-success">{t('admin.current')}</span>}
      </h3>
      <p>
        {m.source_name} · {m.license} ·{' '}
        {m.commercial_use_ok ? t('admin.commercialOk') : t('admin.commercialNo')}
      </p>
      <p className="text-text-muted">{m.attribution_text}</p>
      <p>
        {t('admin.meshStats', {
          mapped: m.mapped_meshes,
          total: m.region_structures,
          missing: m.structures_without_mesh.length,
        })}{' '}
        · {m.files.map((f) => `LOD${f.lod_level}: ${mb(f.size_bytes)}`).join(' · ')}
      </p>
      {m.structures_without_mesh.length > 0 && (
        <p className="text-text-muted">
          {t('admin.withoutMesh')}: {m.structures_without_mesh.join(', ')}
        </p>
      )}
      <details>
        <summary className="cursor-pointer">{t('admin.mappings')}</summary>
        <ErrorLine error={map.error} />
        <table className="mt-2 w-full text-left">
          <tbody>
            {m.mappings.map((mp) => (
              <tr key={mp.mesh_key} className="border-t border-border">
                <td className="py-1 font-mono text-xs">{mp.mesh_key}</td>
                <td>
                  {canEdit && structures.data ? (
                    <select
                      aria-label={mp.mesh_key}
                      className={FIELD}
                      value={mp.structure_id}
                      onChange={(e) => map.mutate({ mesh: mp.mesh_key, structure: e.target.value })}
                    >
                      {!structures.data.items.some((s) => s.id === mp.structure_id) && (
                        <option value={mp.structure_id}>{mp.latin_name}</option>
                      )}
                      {structures.data.items
                        .filter((s) => s.side === 'none')
                        .map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.latin_name}
                          </option>
                        ))}
                    </select>
                  ) : (
                    mp.latin_name
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </article>
  );
}

export function ModelsTab({ isAdmin }: { isAdmin: boolean }) {
  const models = useQuery({ queryKey: ['admin', 'models'], queryFn: getModels });
  return (
    <section className="flex flex-col gap-3">
      {models.data?.map((m) => (
        <ModelCard key={m.id} m={m} canEdit={isAdmin} />
      ))}
    </section>
  );
}

// ── knowledge base

export function KnowledgeTab({ isAdmin }: { isAdmin: boolean }) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const status = useQuery({ queryKey: ['admin', 'knowledge'], queryFn: getKnowledge });
  const reindex = useMutation({
    mutationFn: reindexKnowledge,
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'knowledge'] }),
  });
  const s = status.data;
  return (
    <section className="flex flex-col gap-3 text-sm">
      {s && (
        <dl className="grid max-w-md grid-cols-2 gap-2">
          <dt className="text-text-muted">{t('admin.kb.documents')}</dt>
          <dd>{s.documents}</dd>
          <dt className="text-text-muted">{t('admin.kb.chunks')}</dt>
          <dd>{s.chunks}</dd>
          <dt className="text-text-muted">{t('admin.kb.lastIndexed')}</dt>
          <dd>{s.last_indexed_at ? new Date(s.last_indexed_at).toLocaleString() : '—'}</dd>
          <dt className="text-text-muted">{t('admin.kb.model')}</dt>
          <dd className="font-mono">{s.embedding_model}</dd>
          <dt className="text-text-muted">{t('admin.kb.sources')}</dt>
          <dd>{s.sources.join(', ') || '—'}</dd>
        </dl>
      )}
      {isAdmin && (
        <Button
          size="sm"
          className="self-start"
          disabled={reindex.isPending}
          onClick={() => reindex.mutate()}
        >
          {reindex.isPending ? t('admin.kb.running') : t('admin.kb.reindex')}
        </Button>
      )}
      {reindex.data && (
        <p role="status">
          {t('admin.kb.result', {
            embedded: reindex.data.embedded,
            unchanged: reindex.data.unchanged,
            chunks: reindex.data.chunks,
          })}
        </p>
      )}
      <ErrorLine error={reindex.error} />
    </section>
  );
}

// ── pilot feedback

const CATEGORIES = ['bug', 'idea', 'content', 'praise', 'other'] as const;

export function PilotTab({ isAdmin }: { isAdmin: boolean }) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const [status, setStatus] = useState('open');
  const [category, setCategory] = useState('');
  const list = useQuery({
    queryKey: ['admin', 'pilot', status, category],
    queryFn: () => getProductFeedback(status, category),
  });
  const resolve = useMutation({
    mutationFn: (v: { id: string; status: 'resolved' | 'rejected' }) =>
      resolveProductFeedback(v.id, v.status),
    onSuccess: () => void client.invalidateQueries({ queryKey: ['admin', 'pilot'] }),
  });
  const exporter = useMutation({
    mutationFn: exportProductFeedback,
    onSuccess: (blob) => saveBlob(blob, 'product-feedback.csv'),
  });
  const sum = list.data?.summary;
  return (
    <section className="flex flex-col gap-3 text-sm">
      {sum && (
        <p>
          {t('admin.pilot.summary', {
            total: sum.total,
            open: sum.open,
            avg: sum.average_rating ?? '—',
            rated: sum.rated,
          })}{' '}
          {CATEGORIES.filter((c) => sum.by_category[c])
            .map((c) => `${t(`feedback.categories.${c}`)}: ${sum.by_category[c]}`)
            .join(' · ')}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label={t('admin.status')}
          className={FIELD}
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="">{t('admin.pilot.all')}</option>
          {['open', 'resolved', 'rejected'].map((s) => (
            <option key={s} value={s}>
              {t(`admin.pilot.statuses.${s}`)}
            </option>
          ))}
        </select>
        <select
          aria-label={t('feedback.category')}
          className={FIELD}
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="">{t('admin.pilot.all')}</option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {t(`feedback.categories.${c}`)}
            </option>
          ))}
        </select>
        {isAdmin && (
          <Button
            size="sm"
            variant="secondary"
            disabled={exporter.isPending}
            onClick={() => exporter.mutate()}
          >
            {t('admin.pilot.export')}
          </Button>
        )}
      </div>
      <ErrorLine error={exporter.error ?? resolve.error} />
      {list.data?.items.length === 0 && <p className="text-text-muted">{t('admin.pilot.empty')}</p>}
      <ul className="flex flex-col gap-2">
        {list.data?.items.map((f) => (
          <li
            key={f.id}
            className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface p-3"
          >
            <span className="rounded-full border border-border px-2 py-0.5 text-xs">
              {t(`feedback.categories.${f.category}`)}
              {f.rating ? ` · ${'★'.repeat(f.rating)}` : ''}
            </span>
            <span className="flex-1 whitespace-pre-wrap">{f.message}</span>
            <span className="text-xs text-text-muted">
              {f.page ?? ''} · {new Date(f.created_at).toLocaleDateString()}
            </span>
            {f.status === 'open' && (
              <>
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
              </>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

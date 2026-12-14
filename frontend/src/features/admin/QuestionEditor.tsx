/** Full question editor (PRD US-805): type, target, difficulty, uz/en texts, answers or pairs. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { type FormEvent, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';

import {
  type AdminQuestion,
  getStructures,
  type Localized,
  type QuestionBody,
  type QuestionKind,
  saveQuestion,
} from './api';
import { ErrorLine, FIELD } from './ContentTabs';

const blank = (): Localized => ({ uz: '', en: '' });

function toBody(q?: AdminQuestion): QuestionBody {
  if (!q) {
    return {
      type: 'single',
      structure_id: null,
      difficulty: 2,
      prompt: blank(),
      explanation: null,
      answers: [
        { content: blank(), is_correct: true },
        { content: blank(), is_correct: false },
      ],
      match_pairs: [],
      is_demo: false,
    };
  }
  const loc = (v: Record<string, string> | null | undefined): Localized => ({
    uz: v?.uz ?? '',
    en: v?.en ?? '',
  });
  return {
    type: q.type as QuestionKind,
    structure_id: q.structure_id,
    difficulty: q.difficulty,
    prompt: loc(q.prompt),
    explanation: q.explanation ? loc(q.explanation) : null,
    answers: q.answers.map((a) => ({
      id: a.id,
      content: loc(a.content),
      is_correct: a.is_correct,
    })),
    match_pairs: (q.match_pairs ?? []).map((p) => ({
      id: p.id,
      left: loc(p.left),
      right: loc(p.right),
    })),
    is_demo: q.is_demo,
  };
}

function Bilingual({
  label,
  value,
  onChange,
  required = true,
}: {
  label: string;
  value: Localized;
  onChange: (v: Localized) => void;
  required?: boolean;
}) {
  return (
    <fieldset className="grid gap-2 sm:grid-cols-2">
      <legend className="mb-1 text-sm font-semibold">{label}</legend>
      {(['uz', 'en'] as const).map((lng) => (
        <label key={lng} className="flex flex-col gap-1 text-sm">
          <span className="text-xs text-text-muted uppercase">{lng}</span>
          <input
            className={FIELD}
            value={value[lng]}
            required={required}
            maxLength={1000}
            onChange={(e) => onChange({ ...value, [lng]: e.target.value })}
          />
        </label>
      ))}
    </fieldset>
  );
}

export function QuestionEditor({
  question,
  onDone,
}: {
  question?: AdminQuestion | undefined;
  onDone: () => void;
}) {
  const { t } = useTranslation();
  const client = useQueryClient();
  const [body, setBody] = useState<QuestionBody>(() => toBody(question));
  const structures = useQuery({
    queryKey: ['admin', 'structures', '', 'all'],
    queryFn: () => getStructures('', 1, 100),
  });
  const save = useMutation({
    mutationFn: () => {
      const clean: QuestionBody = {
        ...body,
        explanation:
          body.explanation && (body.explanation.uz || body.explanation.en)
            ? body.explanation
            : null,
        answers: body.type === 'single' || body.type === 'multi' ? body.answers : [],
        match_pairs: body.type === 'match' ? body.match_pairs : [],
      };
      return saveQuestion(clean, question?.id);
    },
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['admin', 'questions'] });
      onDone();
    },
  });
  const set = (patch: Partial<QuestionBody>) => setBody({ ...body, ...patch });
  const choice = body.type === 'single' || body.type === 'multi';
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };

  return (
    <form
      onSubmit={submit}
      aria-label={t('admin.q.editor')}
      className="flex flex-col gap-4 rounded-md border border-border bg-surface p-4"
    >
      {question && <p className="text-xs text-text-muted">{t('admin.q.inUseNote')}</p>}
      <div className="flex flex-wrap gap-3">
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.q.type')}
          <select
            className={FIELD}
            value={body.type}
            onChange={(e) => set({ type: e.target.value as QuestionKind })}
          >
            {(['single', 'multi', 'match', 'find_in_3d'] as const).map((k) => (
              <option key={k} value={k}>
                {t(`admin.q.types.${k}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.q.difficulty')}
          <select
            className={FIELD}
            value={body.difficulty}
            onChange={(e) => set({ difficulty: Number(e.target.value) })}
          >
            {[1, 2, 3].map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {t('admin.q.structure')}
          <select
            className={FIELD}
            value={body.structure_id ?? ''}
            required={body.type === 'find_in_3d'}
            onChange={(e) => set({ structure_id: e.target.value || null })}
          >
            <option value="">—</option>
            {structures.data?.items
              .filter((s) => s.side === 'none')
              .map((s) => (
                <option key={s.id} value={s.id}>
                  {s.latin_name}
                </option>
              ))}
          </select>
        </label>
        <label className="flex items-center gap-2 self-end text-sm">
          <input
            type="checkbox"
            checked={body.is_demo}
            onChange={(e) => set({ is_demo: e.target.checked })}
          />
          {t('admin.isDemo')}
        </label>
      </div>

      <Bilingual
        label={t('admin.q.prompt')}
        value={body.prompt}
        onChange={(prompt) => set({ prompt })}
      />
      <Bilingual
        label={t('admin.q.explanation')}
        value={body.explanation ?? blank()}
        required={false}
        onChange={(explanation) => set({ explanation })}
      />

      {choice && (
        <fieldset className="flex flex-col gap-3">
          <legend className="text-sm font-semibold">{t('admin.q.answers')}</legend>
          {body.answers.map((a, i) => (
            <div
              key={a.id ?? `new-${i}`}
              className="flex flex-col gap-2 border-l-2 border-border pl-3"
            >
              <Bilingual
                label={t('admin.q.answerN', { n: i + 1 })}
                value={a.content}
                onChange={(content) =>
                  set({ answers: body.answers.map((x, j) => (j === i ? { ...x, content } : x)) })
                }
              />
              <div className="flex gap-3 text-sm">
                <label className="flex items-center gap-2">
                  <input
                    type={body.type === 'single' ? 'radio' : 'checkbox'}
                    name="correct"
                    checked={a.is_correct}
                    onChange={(e) =>
                      set({
                        answers: body.answers.map((x, j) =>
                          body.type === 'single'
                            ? { ...x, is_correct: j === i }
                            : j === i
                              ? { ...x, is_correct: e.target.checked }
                              : x,
                        ),
                      })
                    }
                  />
                  {t('admin.q.correct')}
                </label>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={body.answers.length <= 2}
                  onClick={() => set({ answers: body.answers.filter((_, j) => j !== i) })}
                >
                  {t('admin.remove')}
                </Button>
              </div>
            </div>
          ))}
          <Button
            type="button"
            size="sm"
            variant="secondary"
            className="self-start"
            disabled={body.answers.length >= 8}
            onClick={() =>
              set({ answers: [...body.answers, { content: blank(), is_correct: false }] })
            }
          >
            {t('admin.q.addAnswer')}
          </Button>
        </fieldset>
      )}

      {body.type === 'match' && (
        <fieldset className="flex flex-col gap-3">
          <legend className="text-sm font-semibold">{t('admin.q.pairs')}</legend>
          {body.match_pairs.map((p, i) => (
            <div
              key={p.id ?? `new-${i}`}
              className="flex flex-col gap-2 border-l-2 border-border pl-3"
            >
              <Bilingual
                label={t('admin.q.left', { n: i + 1 })}
                value={p.left}
                onChange={(left) =>
                  set({
                    match_pairs: body.match_pairs.map((x, j) => (j === i ? { ...x, left } : x)),
                  })
                }
              />
              <Bilingual
                label={t('admin.q.right', { n: i + 1 })}
                value={p.right}
                onChange={(right) =>
                  set({
                    match_pairs: body.match_pairs.map((x, j) => (j === i ? { ...x, right } : x)),
                  })
                }
              />
              <Button
                type="button"
                size="sm"
                variant="secondary"
                className="self-start"
                onClick={() => set({ match_pairs: body.match_pairs.filter((_, j) => j !== i) })}
              >
                {t('admin.remove')}
              </Button>
            </div>
          ))}
          <Button
            type="button"
            size="sm"
            variant="secondary"
            className="self-start"
            disabled={body.match_pairs.length >= 8}
            onClick={() =>
              set({ match_pairs: [...body.match_pairs, { left: blank(), right: blank() }] })
            }
          >
            {t('admin.q.addPair')}
          </Button>
        </fieldset>
      )}

      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={save.isPending}>
          {t('admin.save')}
        </Button>
        <Button type="button" size="sm" variant="secondary" onClick={onDone}>
          {t('admin.cancel')}
        </Button>
      </div>
      <ErrorLine error={save.error} />
    </form>
  );
}

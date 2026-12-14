import { useTranslation } from 'react-i18next';

import { cn } from '@/lib/utils';

import type { GivenAnswer, PublicQuestion } from './api';
import { chooseOption, setPair } from './answers';
import { FindIn3D } from './FindIn3D';

interface Props {
  question: PublicQuestion;
  answer: GivenAnswer | undefined;
  onChange: (answer: GivenAnswer) => void;
}

/** One question during an attempt. Inputs are native controls (keyboard + screen readers). */
export function QuestionView({ question, answer, onChange }: Props) {
  const { t } = useTranslation();
  const chosen = new Set(answer?.option_ids ?? []);

  return (
    <fieldset className="flex flex-col gap-4">
      <legend className="mb-2">
        <span className="block text-xs font-semibold tracking-wide text-accent uppercase">
          {t(`quiz.types.${question.type}`)}
        </span>
        <span className="mt-1 block font-display text-xl font-bold">{question.prompt}</span>
        {question.review_status !== 'approved' && (
          <span className="mt-2 inline-block rounded-full border border-warning/50 px-2 py-0.5 text-xs text-warning">
            {t('quiz.unreviewed')}
          </span>
        )}
      </legend>

      {(question.type === 'single' || question.type === 'multi') && (
        <div className="flex flex-col gap-2">
          {question.options?.map((o) => (
            <label
              key={o.id}
              className={cn(
                'flex cursor-pointer items-center gap-3 rounded-md border px-4 py-3',
                chosen.has(o.id) ? 'border-accent bg-accent/10' : 'border-border bg-surface',
              )}
            >
              <input
                type={question.type === 'single' ? 'radio' : 'checkbox'}
                name={`q-${question.id}`}
                checked={chosen.has(o.id)}
                onChange={() => onChange(chooseOption(question, answer, o.id))}
                className="accent-[var(--accent)]"
              />
              <span className={/^[A-Z][a-z]/.test(o.text) ? 'font-latin' : undefined}>
                {o.text}
              </span>
            </label>
          ))}
        </div>
      )}

      {question.type === 'match' && (
        <div className="flex flex-col gap-2">
          {question.match_left?.map((left) => {
            const current = answer?.pairs?.find((p) => p.left === left.id)?.right ?? '';
            return (
              <label
                key={left.id}
                className="grid grid-cols-1 items-center gap-2 rounded-md border border-border bg-surface px-4 py-3 sm:grid-cols-2"
              >
                <span className="font-latin">{left.text}</span>
                <select
                  value={current}
                  onChange={(e) => onChange(setPair(answer, left.id, e.target.value))}
                  className="h-10 rounded-md border border-border bg-bg px-2"
                >
                  <option value="">{t('quiz.choose')}</option>
                  {question.match_right?.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.text}
                    </option>
                  ))}
                </select>
              </label>
            );
          })}
        </div>
      )}

      {question.type === 'find_in_3d' && question.model_code && (
        <>
          <p className="text-sm text-text-muted">{t('quiz.findHint')}</p>
          <FindIn3D
            modelCode={question.model_code}
            value={answer?.structure_id ?? null}
            onPick={(id) => onChange({ structure_id: id })}
          />
        </>
      )}
    </fieldset>
  );
}

import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useParams } from 'react-router';

import { buttonVariants } from '@/components/ui/button-variants';
import { cn } from '@/lib/utils';

import { getResult, type ResultItem } from './api';
import { formatClock } from './answers';
import { FindIn3D } from './FindIn3D';

function correctText(item: ResultItem): string {
  const q = item.question;
  if (q.type === 'single' || q.type === 'multi') {
    const ids = new Set(item.correct.option_ids ?? []);
    return (q.options ?? [])
      .filter((o) => ids.has(o.id))
      .map((o) => o.text)
      .join(', ');
  }
  if (q.type === 'match') {
    const right = new Map((q.match_right ?? []).map((r) => [r.id, r.text]));
    const left = new Map((q.match_left ?? []).map((l) => [l.id, l.text]));
    return (item.correct.pairs ?? [])
      .map((p) => `${left.get(p.left) ?? ''} — ${right.get(p.right) ?? ''}`)
      .join('; ');
  }
  return '';
}

function givenText(item: ResultItem): string {
  const q = item.question;
  const g = item.given;
  if (!g) return '';
  if (q.type === 'single' || q.type === 'multi') {
    const ids = new Set(g.option_ids ?? []);
    return (q.options ?? [])
      .filter((o) => ids.has(o.id))
      .map((o) => o.text)
      .join(', ');
  }
  if (q.type === 'match') {
    const right = new Map((q.match_right ?? []).map((r) => [r.id, r.text]));
    const left = new Map((q.match_left ?? []).map((l) => [l.id, l.text]));
    return (g.pairs ?? [])
      .map((p) => `${left.get(p.left) ?? ''} — ${right.get(p.right) ?? ''}`)
      .join('; ');
  }
  return '';
}

/** /app/quiz/:attemptId/result — score, time, correct answers (PRD US-605). */
export function QuizResultPage() {
  const { attemptId = '' } = useParams();
  const { t, i18n } = useTranslation();
  const [shown3d, setShown3d] = useState<string | null>(null);
  const result = useQuery({
    queryKey: ['result', attemptId, i18n.language],
    queryFn: () => getResult(attemptId, i18n.language),
  });

  if (result.isPending) return <p className="p-8 text-text-muted">{t('common.loading')}</p>;
  if (result.isError) {
    return (
      <p role="alert" className="p-8 text-danger">
        {t('common.loadError')}
      </p>
    );
  }
  const r = result.data;
  return (
    <main className="mx-auto flex max-w-[900px] flex-col gap-6 px-6 py-10">
      <header className="flex flex-col gap-2">
        <h1 className="font-display text-3xl font-extrabold">{r.attempt.quiz_title}</h1>
        {r.attempt.status === 'expired' && (
          <p className="text-sm text-warning">{t('quiz.expired')}</p>
        )}
        <dl className="mt-2 grid grid-cols-3 gap-4">
          <div className="rounded-lg border border-border bg-surface p-4">
            <dt className="text-sm text-text-muted">{t('quiz.score')}</dt>
            <dd className="font-display text-2xl font-extrabold">
              {r.score} / {r.max_score}
            </dd>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4">
            <dt className="text-sm text-text-muted">{t('quiz.percent')}</dt>
            <dd className="font-display text-2xl font-extrabold">{r.percent}%</dd>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4">
            <dt className="text-sm text-text-muted">{t('quiz.duration')}</dt>
            <dd className="font-display text-2xl font-extrabold">{formatClock(r.duration_sec)}</dd>
          </div>
        </dl>
      </header>

      <ol className="flex flex-col gap-3">
        {r.items.map((item) => {
          const ok = item.points >= 1;
          const partial = item.points > 0 && !ok;
          return (
            <li
              key={item.question.id}
              className={cn(
                'rounded-lg border p-4',
                ok ? 'border-success/50' : partial ? 'border-warning/50' : 'border-danger/50',
              )}
            >
              <p className="font-semibold">
                {item.question.order}. {item.question.prompt}
              </p>
              <p className="mt-1 text-sm">
                <span className={ok ? 'text-success' : partial ? 'text-warning' : 'text-danger'}>
                  {ok ? t('quiz.correct') : partial ? t('quiz.partial') : t('quiz.wrong')}
                </span>{' '}
                · {t('quiz.points', { points: item.points })}
              </p>
              {item.question.type !== 'find_in_3d' && (
                <>
                  <p className="mt-2 text-sm text-text-muted">
                    {t('quiz.yourAnswer')}: {givenText(item) || t('quiz.noAnswer')}
                  </p>
                  <p className="text-sm">
                    {t('quiz.rightAnswer')}: {correctText(item)}
                  </p>
                </>
              )}
              {item.question.type === 'find_in_3d' && item.structure_code && (
                <div className="mt-2 flex flex-col gap-2">
                  <button
                    type="button"
                    className="self-start text-sm font-semibold text-accent underline"
                    onClick={() =>
                      setShown3d(shown3d === item.question.id ? null : item.question.id)
                    }
                  >
                    {t('quiz.show3d')}
                  </button>
                  {shown3d === item.question.id && item.question.model_code && (
                    <FindIn3D
                      modelCode={item.question.model_code}
                      value={null}
                      highlightCode={item.structure_code}
                    />
                  )}
                </div>
              )}
              {item.explanation && (
                <p className="mt-2 text-sm text-text-muted">{item.explanation}</p>
              )}
            </li>
          );
        })}
      </ol>
      <div className="flex gap-3">
        <Link to="/app/quiz" className={buttonVariants({ variant: 'secondary', size: 'sm' })}>
          {t('quiz.backToList')}
        </Link>
        <Link to="/app" className={buttonVariants({ variant: 'ghost', size: 'sm' })}>
          {t('nav.dashboard')}
        </Link>
      </div>
    </main>
  );
}

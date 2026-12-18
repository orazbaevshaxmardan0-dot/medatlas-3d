import { useMutation, useQuery } from '@tanstack/react-query';
import type { TFunction } from 'i18next';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router';

import { useAuthStore } from '@/features/auth/store';
import { startAttempt } from '@/features/quiz/api';
import { ReviewPanel } from '@/features/quiz/ReviewPanel';
import { cn } from '@/lib/utils';

import { getBookmarks, getSummary, type ProgressSummary } from './api';

const pct = (v: number) => `${Math.round(v * 100)}%`;

function hoursMinutes(total: number, t: TFunction): string {
  const h = Math.floor(total / 3600);
  const m = Math.round((total % 3600) / 60);
  return h ? t('dashboard.hm', { h, m }) : t('dashboard.m', { m });
}

function WeeklyChart({ days }: { days: ProgressSummary['weekly_time'] }) {
  const { t } = useTranslation();
  const minutes = days.map((d) => Math.round(d.seconds / 60));
  const max = Math.max(30, ...minutes);
  // Own short day names: browsers often lack Uzbek Intl data. Dates are UTC calendar days.
  const dayName = (iso: string) => t(`dashboard.days.${new Date(`${iso}T00:00:00Z`).getUTCDay()}`);
  return (
    <figure className="flex flex-col gap-3">
      <figcaption className="text-sm text-text-muted">{t('dashboard.weekly')}</figcaption>
      <div className="flex h-36 items-end gap-2" aria-hidden="true">
        {days.map((d, i) => (
          <div key={d.date} className="flex flex-1 flex-col items-center gap-1">
            <div
              className="w-full rounded-t-sm bg-accent"
              style={{ height: `${((minutes[i] ?? 0) / max) * 100}%`, minHeight: 2 }}
            />
            <span className="text-xs text-text-muted">{dayName(d.date)}</span>
          </div>
        ))}
      </div>
      {/* Same data as a table for screen readers (WCAG 1.1.1). */}
      <table className="sr-only">
        <caption>{t('dashboard.weekly')}</caption>
        <tbody>
          {days.map((d, i) => (
            <tr key={d.date}>
              <th scope="row">{d.date}</th>
              <td>{t('dashboard.m', { m: minutes[i] })}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}

/** /app — student dashboard (PRD US-701). */
export function DashboardPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const summary = useQuery({
    queryKey: ['progress', i18n.language],
    queryFn: () => getSummary(i18n.language),
  });
  const bookmarks = useQuery({ queryKey: ['bookmarks'], queryFn: getBookmarks });
  const start = useMutation({
    mutationFn: (quizId: string) => startAttempt(quizId, i18n.language),
    onSuccess: (a) => void navigate(`/app/quiz/${a.id}`),
  });

  if (summary.isPending) return <p className="p-8 text-text-muted">{t('common.loading')}</p>;
  if (summary.isError) {
    return (
      <p role="alert" className="p-8 text-danger">
        {t('common.loadError')}
      </p>
    );
  }
  const s = summary.data;
  const uz = i18n.language.startsWith('uz');

  return (
    <main className="mx-auto flex max-w-[1200px] flex-col gap-6 px-6 py-8">
      <header>
        <h1 className="font-display text-3xl font-extrabold">
          {t('dashboard.welcome', { name: user?.full_name.split(' ')[0] ?? '' })}
        </h1>
      </header>

      <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          [t('dashboard.mastery'), pct(s.overall_mastery)],
          [t('dashboard.viewed'), `${s.structures_viewed} / ${s.structures_total}`],
          [
            t('dashboard.quizzes'),
            s.avg_score === null
              ? String(s.quizzes_taken)
              : t('dashboard.quizzesAvg', { n: s.quizzes_taken, avg: Math.round(s.avg_score) }),
          ],
          [t('dashboard.time'), hoursMinutes(s.time_spent_sec, t)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg border border-border bg-surface p-5">
            <dt className="text-sm text-text-muted">{label}</dt>
            <dd className="mt-1 font-display text-2xl font-extrabold">{value}</dd>
          </div>
        ))}
      </dl>

      <ReviewPanel />

      <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
        <section className="rounded-lg border border-border bg-surface p-5">
          <WeeklyChart days={s.weekly_time} />
        </section>
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 font-display text-lg font-bold">{t('dashboard.groups')}</h2>
          <ul className="flex flex-col gap-2">
            {s.groups.map((g) => (
              <li key={g.group} className="grid grid-cols-[1fr_120px_48px] items-center gap-3">
                <span className="truncate text-sm">{g.name}</span>
                <span className="h-2 overflow-hidden rounded-full bg-bg" aria-hidden="true">
                  <span
                    className={cn(
                      'block h-full',
                      g.mastery >= 0.75
                        ? 'bg-success'
                        : g.mastery < 0.5
                          ? 'bg-warning'
                          : 'bg-accent',
                    )}
                    style={{ width: pct(g.mastery) }}
                  />
                </span>
                <span className="text-right text-sm tabular-nums">{pct(g.mastery)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 font-display text-lg font-bold">{t('dashboard.recommendations')}</h2>
          <ul className="flex flex-col gap-2">
            {s.recommendations.map((r) => (
              <li key={`${r.kind}-${r.target ?? ''}`}>
                {r.kind === 'explore_model' ? (
                  <Link to="/explorer" className="text-sm font-semibold text-accent underline">
                    {r.title}
                  </Link>
                ) : r.target && /^[0-9a-f-]{36}$/.test(r.target) ? (
                  <button
                    type="button"
                    disabled={start.isPending}
                    onClick={() => r.target && start.mutate(r.target)}
                    className="text-left text-sm font-semibold text-accent underline"
                  >
                    {r.title}
                  </button>
                ) : (
                  <Link to="/app/quiz" className="text-sm font-semibold text-accent underline">
                    {r.title}
                  </Link>
                )}
              </li>
            ))}
            {s.recommendations.length === 0 && (
              <li className="text-sm text-text-muted">{t('dashboard.noRecommendations')}</li>
            )}
          </ul>
        </section>
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 font-display text-lg font-bold">{t('dashboard.recent')}</h2>
          <ul className="flex flex-col gap-2">
            {s.recent_attempts.map((a) => (
              <li key={a.id} className="flex items-center justify-between gap-2 text-sm">
                <Link
                  to={a.status === 'in_progress' ? `/app/quiz/${a.id}` : `/app/quiz/${a.id}/result`}
                  className="truncate text-accent underline"
                >
                  {a.quiz_title}
                </Link>
                <span className="tabular-nums text-text-muted">
                  {a.score !== null && a.max_score
                    ? `${Math.round((100 * a.score) / a.max_score)}%`
                    : t('dashboard.inProgress')}
                </span>
              </li>
            ))}
            {s.recent_attempts.length === 0 && (
              <li className="text-sm text-text-muted">{t('dashboard.noAttempts')}</li>
            )}
          </ul>
        </section>
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 font-display text-lg font-bold">{t('dashboard.bookmarks')}</h2>
          <ul className="flex flex-col gap-2 text-sm">
            {bookmarks.data?.map((b) => (
              <li key={b.id}>
                <span>{(uz ? b.names.uz : b.names.en) ?? b.names.latin}</span>{' '}
                <span className="font-latin text-text-muted">{b.names.latin}</span>
              </li>
            ))}
            {bookmarks.data?.length === 0 && (
              <li className="text-text-muted">{t('dashboard.noBookmarks')}</li>
            )}
          </ul>
        </section>
      </div>
    </main>
  );
}

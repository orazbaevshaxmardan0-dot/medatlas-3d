import { useMutation, useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { Button } from '@/components/ui/button';

import { getReviewStatus, startReview } from './api';

// Numeric: browsers have no month names for Uzbek and would print "M12".
const NUMERIC_DATE: Intl.DateTimeFormatOptions = {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
};

/** Spaced repetition: questions the student missed, due again by Leitner box (ADR-070). */
export function ReviewPanel() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const status = useQuery({ queryKey: ['review'], queryFn: getReviewStatus, staleTime: 0 });
  const start = useMutation({
    mutationFn: () => startReview(i18n.language),
    onSuccess: (attempt) => void navigate(`/app/quiz/${attempt.id}`),
  });

  // A failed status request hides the panel: quizzes still work without it.
  if (!status.data) return null;
  const { due, total, boxes, next_due_at: nextDue } = status.data;
  const when = nextDue ? new Date(nextDue).toLocaleString(i18n.language, NUMERIC_DATE) : null;

  return (
    <section
      aria-labelledby="review-title"
      className="flex flex-col gap-3 rounded-lg border border-accent/40 bg-surface p-5"
    >
      <h2 id="review-title" className="font-display text-lg font-bold">
        {t('quiz.review.title')}
      </h2>
      <p className="text-sm text-text-muted">
        {due > 0
          ? t('quiz.review.due', { count: due })
          : total > 0
            ? t('quiz.review.nothingDue', { when })
            : t('quiz.review.intro')}
      </p>
      {total > 0 && (
        <ol aria-label={t('quiz.review.boxes')} className="flex gap-2">
          {boxes.map((count, i) => (
            <li
              key={i}
              className="flex min-w-12 flex-col items-center rounded-md border border-border px-2 py-1 text-xs"
            >
              <span className="text-text-muted">{t('quiz.review.box', { n: i + 1 })}</span>
              <span className="font-bold">{count}</span>
            </li>
          ))}
        </ol>
      )}
      {start.isError && (
        <p role="alert" className="text-sm text-danger">
          {t('common.loadError')}
        </p>
      )}
      {due > 0 && (
        <Button
          size="sm"
          className="self-start"
          disabled={start.isPending}
          onClick={() => start.mutate()}
        >
          {t('quiz.review.start')}
        </Button>
      )}
    </section>
  );
}

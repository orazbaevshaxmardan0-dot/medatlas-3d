import { useMutation, useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { Button } from '@/components/ui/button';
import { ApiError } from '@/lib/api';

import { listQuizzes, startAttempt } from './api';
import { ReviewPanel } from './ReviewPanel';

/** /app/quiz — choose a topic (PRD US-601). */
export function QuizListPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const quizzes = useQuery({
    queryKey: ['quizzes', i18n.language],
    queryFn: () => listQuizzes(i18n.language),
  });
  const start = useMutation({
    mutationFn: (quizId: string) => startAttempt(quizId, i18n.language),
    onSuccess: (attempt) => void navigate(`/app/quiz/${attempt.id}`),
  });

  return (
    <main className="mx-auto flex max-w-[960px] flex-col gap-6 px-6 py-10">
      <header>
        <h1 className="font-display text-3xl font-extrabold">{t('quiz.title')}</h1>
        <p className="mt-2 text-text-muted">{t('quiz.subtitle')}</p>
      </header>
      <ReviewPanel />
      {quizzes.isPending && <p className="text-text-muted">{t('common.loading')}</p>}
      {quizzes.isError && (
        <p role="alert" className="text-danger">
          {t('common.loadError')}
        </p>
      )}
      {start.isError && (
        <p role="alert" className="text-danger">
          {start.error instanceof ApiError && start.error.code === 'QUIZ_EMPTY'
            ? t('quiz.empty')
            : t('common.loadError')}
        </p>
      )}
      <ul className="grid gap-4 sm:grid-cols-2">
        {quizzes.data?.map((quiz) => (
          <li
            key={quiz.id}
            className="flex flex-col gap-3 rounded-lg border border-border bg-surface p-5"
          >
            <h2 className="font-display text-lg font-bold">{quiz.title}</h2>
            {quiz.description && <p className="text-sm text-text-muted">{quiz.description}</p>}
            <p className="text-sm text-text-muted">
              {t('quiz.meta', {
                count: quiz.question_count,
                minutes: quiz.time_limit_sec ? Math.round(quiz.time_limit_sec / 60) : '—',
              })}
            </p>
            <Button
              size="sm"
              className="self-start"
              disabled={start.isPending}
              onClick={() => start.mutate(quiz.id)}
            >
              {t('quiz.start')}
            </Button>
          </li>
        ))}
      </ul>
      <p className="text-xs text-text-muted">{t('quiz.draftNote')}</p>
    </main>
  );
}

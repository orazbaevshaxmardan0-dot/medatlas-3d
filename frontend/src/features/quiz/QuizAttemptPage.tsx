import { useMutation, useQuery } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate, useNavigate, useParams } from 'react-router';

import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

import { type GivenAnswer, getAttempt, saveAnswer, submitAttempt } from './api';
import { formatClock, isAnswered, secondsLeft } from './answers';
import { QuestionView } from './QuestionView';

/** /app/quiz/:attemptId — answering, timer and auto-submit (PRD US-602..607). */
export function QuizAttemptPage() {
  const { attemptId = '' } = useParams();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const attempt = useQuery({
    queryKey: ['attempt', attemptId, i18n.language],
    queryFn: () => getAttempt(attemptId, i18n.language),
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });
  const [answers, setAnswers] = useState<Record<string, GivenAnswer>>({});
  const [index, setIndex] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const [saveError, setSaveError] = useState(false);
  const loaded = useRef(false);

  useEffect(() => {
    if (attempt.data && !loaded.current) {
      loaded.current = true;
      setAnswers(attempt.data.answers);
    }
  }, [attempt.data]);

  const submit = useMutation({
    mutationFn: () => submitAttempt(attemptId, i18n.language),
    onSettled: () => void navigate(`/app/quiz/${attemptId}/result`, { replace: true }),
  });

  const deadline = attempt.data?.deadline_at ?? null;
  const left = secondsLeft(deadline, now);
  useEffect(() => {
    if (!deadline) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [deadline]);
  // US-603: submit automatically when the time is up.
  const { mutate: doSubmit, isPending: submitting, isIdle } = submit;
  useEffect(() => {
    if (left === 0 && isIdle) doSubmit();
  }, [left, isIdle, doSubmit]);

  const change = useCallback(
    (questionId: string, answer: GivenAnswer) => {
      setAnswers((prev) => ({ ...prev, [questionId]: answer }));
      saveAnswer(attemptId, questionId, answer).then(
        () => setSaveError(false),
        () => setSaveError(true),
      );
    },
    [attemptId],
  );

  if (attempt.isPending) return <p className="p-8 text-text-muted">{t('common.loading')}</p>;
  if (attempt.isError) {
    return (
      <p role="alert" className="p-8 text-danger">
        {t('common.loadError')}
      </p>
    );
  }
  const data = attempt.data;
  if (data.status !== 'in_progress') return <Navigate to={`/app/quiz/${data.id}/result`} replace />;

  const question = data.questions[index];
  if (!question) return null;
  const answeredCount = data.questions.filter((q) => isAnswered(q, answers[q.id])).length;

  return (
    <main className="mx-auto grid max-w-[1100px] gap-6 px-6 py-8 lg:grid-cols-[1fr_240px]">
      <section className="flex flex-col gap-6">
        <header className="flex flex-wrap items-center gap-4">
          <div className="flex-1">
            <h1 className="font-display text-2xl font-extrabold">{data.quiz.title}</h1>
            <p className="text-sm text-text-muted">
              {t('quiz.progress', {
                n: index + 1,
                total: data.questions.length,
                answered: answeredCount,
              })}
            </p>
          </div>
          {left !== null && (
            <p
              role="timer"
              aria-label={t('quiz.timeLeft')}
              className={cn(
                'rounded-md border px-3 py-1.5 font-mono text-lg',
                left < 60 ? 'border-danger text-danger' : 'border-border',
              )}
            >
              {formatClock(left)}
            </p>
          )}
          <Button size="sm" disabled={submitting} onClick={() => doSubmit()}>
            {t('quiz.finish')}
          </Button>
        </header>

        <QuestionView
          key={question.id}
          question={question}
          answer={answers[question.id]}
          onChange={(a) => change(question.id, a)}
        />
        {saveError && (
          <p role="alert" className="text-sm text-danger">
            {t('quiz.saveError')}
          </p>
        )}

        <div className="flex justify-between">
          <Button
            variant="secondary"
            size="sm"
            disabled={index === 0}
            onClick={() => setIndex(index - 1)}
          >
            {t('quiz.prev')}
          </Button>
          {index < data.questions.length - 1 ? (
            <Button size="sm" onClick={() => setIndex(index + 1)}>
              {t('quiz.next')}
            </Button>
          ) : (
            <Button size="sm" disabled={submitting} onClick={() => doSubmit()}>
              {t('quiz.finish')}
            </Button>
          )}
        </div>
      </section>

      <nav aria-label={t('quiz.navigator')} className="flex flex-col gap-3">
        <h2 className="text-xs font-semibold tracking-wide text-text-muted uppercase">
          {t('quiz.navigator')}
        </h2>
        <ol className="grid grid-cols-5 gap-2">
          {data.questions.map((q, i) => {
            const done = isAnswered(q, answers[q.id]);
            return (
              <li key={q.id}>
                <button
                  type="button"
                  aria-current={i === index ? 'step' : undefined}
                  aria-label={t(done ? 'quiz.navAnswered' : 'quiz.navEmpty', { n: i + 1 })}
                  onClick={() => setIndex(i)}
                  className={cn(
                    'h-10 w-10 rounded-md text-sm font-semibold',
                    done ? 'bg-surface-raised text-text' : 'text-text-muted',
                    i === index ? 'border-2 border-accent' : 'border border-border',
                  )}
                >
                  {i + 1}
                </button>
              </li>
            );
          })}
        </ol>
      </nav>
    </main>
  );
}

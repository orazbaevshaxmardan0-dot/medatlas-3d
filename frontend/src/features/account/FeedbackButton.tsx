import { useMutation } from '@tanstack/react-query';
import { type FormEvent, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation } from 'react-router';

import { Button } from '@/components/ui/button';
import { ApiError } from '@/lib/api';

import { type ProductCategory, sendProductFeedback } from './api';

const CATEGORIES: ProductCategory[] = ['idea', 'bug', 'content', 'praise', 'other'];
const FIELD = 'rounded-md border border-border bg-bg px-3 text-sm';

/**
 * Pilot feedback (Phase 10): a header button opening a small form. Only the route path is
 * sent with it, never the query string or the fragment (which may hold tokens).
 */
export function FeedbackButton() {
  const { t } = useTranslation();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState<ProductCategory>('idea');
  const [rating, setRating] = useState<number | null>(null);
  const [message, setMessage] = useState('');
  const opener = useRef<HTMLButtonElement>(null);
  const first = useRef<HTMLSelectElement>(null);

  const send = useMutation({
    mutationFn: () =>
      sendProductFeedback({ category, rating, message: message.trim(), page: location.pathname }),
    onSuccess: () => {
      setMessage('');
      setRating(null);
    },
  });

  const close = () => {
    setOpen(false);
    send.reset();
    opener.current?.focus();
  };

  useEffect(() => {
    if (!open) return;
    first.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
    // close only changes with render; re-subscribing on open is enough
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (message.trim().length >= 3) send.mutate();
  };

  return (
    <>
      <button
        ref={opener}
        type="button"
        onClick={() => setOpen(true)}
        className="h-10 rounded-md border border-border bg-surface-raised px-3 text-sm font-semibold"
      >
        {t('feedback.open')}
      </button>
      {open && (
        <div
          className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) close();
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="feedback-title"
            className="flex w-full max-w-md flex-col gap-4 rounded-lg border border-border bg-surface p-5"
          >
            <h2 id="feedback-title" className="font-display text-lg font-bold">
              {t('feedback.title')}
            </h2>
            {send.isSuccess ? (
              <>
                <p role="status">{t('feedback.thanks')}</p>
                <Button size="sm" className="self-start" autoFocus onClick={close}>
                  {t('feedback.close')}
                </Button>
              </>
            ) : (
              <form onSubmit={submit} className="flex flex-col gap-3">
                <p className="text-sm text-text-muted">{t('feedback.privacy')}</p>
                <label className="flex flex-col gap-1 text-sm">
                  {t('feedback.category')}
                  <select
                    ref={first}
                    className={`h-10 ${FIELD}`}
                    value={category}
                    onChange={(e) => setCategory(e.target.value as ProductCategory)}
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {t(`feedback.categories.${c}`)}
                      </option>
                    ))}
                  </select>
                </label>
                <fieldset className="flex flex-col gap-1 text-sm">
                  <legend>{t('feedback.rating')}</legend>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((n) => (
                      <button
                        key={n}
                        type="button"
                        aria-pressed={rating === n}
                        aria-label={t('feedback.stars', { n })}
                        onClick={() => setRating(rating === n ? null : n)}
                        className={`h-9 w-9 rounded-md border border-border ${
                          rating !== null && n <= rating ? 'bg-accent text-accent-fg' : 'bg-bg'
                        }`}
                      >
                        ★
                      </button>
                    ))}
                  </div>
                </fieldset>
                <label className="flex flex-col gap-1 text-sm">
                  {t('feedback.message')}
                  <textarea
                    className={`min-h-28 py-2 ${FIELD}`}
                    value={message}
                    maxLength={2000}
                    required
                    onChange={(e) => setMessage(e.target.value)}
                  />
                </label>
                {send.isError && (
                  <p role="alert" className="text-sm text-danger">
                    {send.error instanceof ApiError && send.error.status === 429
                      ? t('feedback.tooMany')
                      : t('common.loadError')}
                  </p>
                )}
                <div className="flex gap-2">
                  <Button
                    type="submit"
                    size="sm"
                    disabled={send.isPending || message.trim().length < 3}
                  >
                    {t('feedback.send')}
                  </Button>
                  <Button type="button" size="sm" variant="secondary" onClick={close}>
                    {t('feedback.close')}
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}

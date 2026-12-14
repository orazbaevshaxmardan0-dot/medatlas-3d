import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';
import { useReadiness } from '@/hooks/useReadiness';
import { cn } from '@/lib/utils';

function Row({ label, ok, pending }: { label: string; ok: boolean; pending: boolean }) {
  const { t } = useTranslation();
  return (
    <li className="flex items-center justify-between border-b border-border py-3 last:border-0">
      <span className="font-medium">{label}</span>
      <span
        className={cn(
          'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-sm font-medium',
          pending && 'text-text-muted',
          !pending && ok && 'bg-success/10 text-success',
          !pending && !ok && 'bg-danger/10 text-danger',
        )}
      >
        <span aria-hidden="true">{pending ? '…' : ok ? '✓' : '✕'}</span>
        {pending ? t('status.loading') : ok ? t('status.ok') : t('status.fail')}
      </span>
    </li>
  );
}

export function SystemStatusPage() {
  const { t } = useTranslation();
  const { data, isPending, isError, refetch, isFetching } = useReadiness();
  const apiUp = !isError && data !== undefined;

  return (
    <main className="mx-auto max-w-xl px-6 py-16">
      <h1 className="font-display text-3xl font-bold">{t('status.title')}</h1>
      <p className="mt-2 text-text-muted">{t('status.subtitle')}</p>

      <section className="mt-8 rounded-lg border border-border bg-surface p-5">
        {isError ? (
          <p role="alert" className="text-danger">
            ✕ {t('status.unreachable')}
          </p>
        ) : (
          <ul aria-live="polite">
            <Row label={t('status.api')} ok={apiUp} pending={isPending} />
            <Row
              label={t('status.database')}
              ok={data?.checks.database === 'ok'}
              pending={isPending}
            />
            <Row label={t('status.redis')} ok={data?.checks.redis === 'ok'} pending={isPending} />
          </ul>
        )}
      </section>

      <Button
        variant="secondary"
        className="mt-6"
        onClick={() => void refetch()}
        disabled={isFetching}
      >
        {t('status.retry')}
      </Button>
    </main>
  );
}

import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { buttonVariants } from '@/components/ui/button-variants';

/** Phase 4 placeholder: the full landing page is built from the Phase 3 design later. */
export function LandingPage() {
  const { t } = useTranslation();
  return (
    <main className="mx-auto flex max-w-[1200px] flex-col gap-6 px-6 py-20">
      <span className="self-start rounded-full border border-border px-3 py-1.5 text-sm text-text-muted">
        {t('landing.badge')}
      </span>
      <h1 className="max-w-3xl font-display text-5xl leading-tight font-extrabold tracking-tight">
        {t('landing.title')}
      </h1>
      <p className="max-w-2xl text-lg leading-8 text-text-muted">{t('landing.subtitle')}</p>
      <div className="flex flex-wrap gap-3">
        <Link to="/explorer" className={buttonVariants({ variant: 'primary' })}>
          {t('landing.ctaStart')}
        </Link>
        <Link to="/status" className={buttonVariants({ variant: 'secondary' })}>
          {t('landing.ctaStatus')}
        </Link>
      </div>
      <p className="text-sm text-text-muted">{t('landing.disclaimer')}</p>
    </main>
  );
}

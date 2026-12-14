import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

export function NotFoundPage() {
  const { t } = useTranslation();
  return (
    <main className="mx-auto max-w-xl px-6 py-24 text-center">
      <p className="font-mono text-sm text-text-muted">404</p>
      <h1 className="mt-2 font-display text-3xl font-bold">{t('notFound.title')}</h1>
      <Link to="/" className="mt-6 inline-block text-accent hover:underline">
        {t('notFound.back')}
      </Link>
    </main>
  );
}

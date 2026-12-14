import { useTranslation } from 'react-i18next';
import { Link, NavLink } from 'react-router';

import { Logo } from '@/components/Logo';
import { FeedbackButton } from '@/features/account/FeedbackButton';
import { useAuthStore } from '@/features/auth/store';
import { UserMenu } from '@/features/auth/UserMenu';
import { setLocale, SUPPORTED_LOCALES, type Locale } from '@/lib/i18n';
import { useThemeStore } from '@/lib/theme';
import { cn } from '@/lib/utils';

export function AppHeader() {
  const { t, i18n } = useTranslation();
  const { theme, toggle } = useThemeStore();
  const user = useAuthStore((st) => st.user);
  const reviewer = user?.roles.some((r) => r === 'content_reviewer' || r === 'admin') ?? false;
  const links: [string, string][] = [
    ...(user ? ([['/app', t('nav.dashboard')]] as [string, string][]) : []),
    ['/explorer', t('nav.explorer')],
    ...(user ? ([['/app/quiz', t('nav.quiz')]] as [string, string][]) : []),
    ...(reviewer ? ([['/admin', t('nav.admin')]] as [string, string][]) : []),
    ['/status', t('nav.status')],
  ];

  return (
    <header className="flex h-16 flex-wrap items-center gap-6 border-b border-border bg-surface px-5">
      <Link to="/" className="flex items-center gap-2.5 text-text">
        <Logo />
        <span className="font-display text-lg font-extrabold">
          MedAtlas <span className="text-accent">3D</span>
        </span>
      </Link>
      <nav aria-label={t('nav.main')} className="flex gap-1 text-sm font-medium">
        {links.map(([to, label]) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/app'}
            className={({ isActive }) =>
              cn(
                'rounded-md px-3 py-2',
                isActive ? 'bg-surface-raised text-text' : 'text-text-muted hover:text-text',
              )
            }
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="flex-1" />
      {user && <FeedbackButton />}
      <UserMenu />
      <div
        role="group"
        aria-label={t('nav.language')}
        className="inline-flex rounded-md border border-border bg-bg p-0.5"
      >
        {SUPPORTED_LOCALES.map((lng: Locale) => (
          <button
            key={lng}
            type="button"
            aria-pressed={i18n.language === lng}
            onClick={() => setLocale(lng)}
            className={cn(
              'h-8 rounded-sm px-2.5 text-xs font-semibold uppercase',
              i18n.language === lng ? 'bg-surface-raised text-text' : 'text-text-muted',
            )}
          >
            {lng}
          </button>
        ))}
      </div>
      <button
        type="button"
        onClick={toggle}
        aria-label={theme === 'dark' ? t('nav.themeToLight') : t('nav.themeToDark')}
        className="grid h-10 w-10 place-items-center rounded-md border border-border bg-surface-raised text-text"
      >
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          aria-hidden="true"
        >
          {theme === 'dark' ? (
            <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
          ) : (
            <>
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
            </>
          )}
        </svg>
      </button>
    </header>
  );
}

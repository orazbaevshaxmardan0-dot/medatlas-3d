import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Outlet } from 'react-router';

import { AppHeader } from '@/components/AppHeader';
import { refreshSession } from '@/lib/api';

export function RootLayout() {
  const { t } = useTranslation();
  // Restore the session from the httpOnly refresh cookie once per page load.
  useEffect(() => {
    void refreshSession();
  }, []);

  return (
    <div className="min-h-screen">
      {/* WCAG 2.4.1: first Tab stop skips the header navigation. */}
      <a
        href="#content"
        onClick={(e) => {
          // Move focus without changing the URL: a #hash would be routed by React Router.
          e.preventDefault();
          document.getElementById('content')?.focus();
        }}
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-accent focus:px-3 focus:py-2 focus:text-accent-fg"
      >
        {t('common.skipToContent')}
      </a>
      <AppHeader />
      <div id="content" tabIndex={-1} className="outline-none">
        <Outlet />
      </div>
    </div>
  );
}

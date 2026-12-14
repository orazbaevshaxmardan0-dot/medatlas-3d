import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate, useLocation } from 'react-router';

import { type Role, useAuthStore } from '@/features/auth/store';

/** Route guard: signed-in users only, optionally with one of `roles` (permissions matrix). */
export function RequireAuth({ children, roles }: { children: ReactNode; roles?: Role[] }) {
  const { t } = useTranslation();
  const location = useLocation();
  const status = useAuthStore((s) => s.status);
  const user = useAuthStore((s) => s.user);

  if (status === 'unknown') return <p className="p-8 text-text-muted">{t('common.loading')}</p>;
  if (!user) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  if (roles && !roles.some((r) => user.roles.includes(r))) {
    return (
      <p role="alert" className="p-8 text-danger">
        {t('common.forbidden')}
      </p>
    );
  }
  return children;
}

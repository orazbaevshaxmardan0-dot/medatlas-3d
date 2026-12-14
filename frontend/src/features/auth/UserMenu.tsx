import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router';

import { logout } from './api';
import { useAuthStore } from './store';

/** Header area: login link for guests, name + logout for signed-in users. */
export function UserMenu() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const status = useAuthStore((s) => s.status);

  if (status === 'unknown') return null;
  if (!user) {
    return (
      <Link to="/login" className="rounded-md px-3 py-2 text-sm font-semibold text-accent">
        {t('auth.login.submit')}
      </Link>
    );
  }
  return (
    <div className="flex items-center gap-2 text-sm">
      <Link
        to="/app/settings"
        className="max-w-40 truncate text-text-muted hover:text-text"
        title={user.email}
      >
        {user.full_name}
      </Link>
      <button
        type="button"
        onClick={() => void logout().finally(() => navigate('/'))}
        className="rounded-md px-3 py-2 font-semibold text-accent"
      >
        {t('auth.logout')}
      </button>
    </div>
  );
}

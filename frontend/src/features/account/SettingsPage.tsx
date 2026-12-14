import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { Button } from '@/components/ui/button';
import { useAuthStore } from '@/features/auth/store';
import { ApiError } from '@/lib/api';

import { deleteMyAccount, exportMyData } from './api';
import { ProfileForm } from './ProfileForm';

/** /app/settings — profile (US-204), data export and account deletion (privacy, retention). */
export function SettingsPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const clear = useAuthStore((s) => s.clear);
  const user = useAuthStore((s) => s.user);
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState(false);

  const exporter = useMutation({
    mutationFn: exportMyData,
    onSuccess: (data) => {
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = 'medatlas-export.json';
      a.click();
      URL.revokeObjectURL(url);
    },
  });
  const remover = useMutation({
    mutationFn: () => deleteMyAccount(password),
    onSuccess: () => {
      clear();
      void navigate('/', { replace: true });
    },
  });

  return (
    <main className="mx-auto flex max-w-[720px] flex-col gap-8 px-6 py-10">
      <h1 className="font-display text-3xl font-extrabold">{t('settings.title')}</h1>

      {user && (
        <section className="flex flex-col gap-3 rounded-lg border border-border bg-surface p-5">
          <h2 className="font-display text-lg font-bold">{t('settings.profileTitle')}</h2>
          <ProfileForm key={user.id} user={user} />
        </section>
      )}

      <section className="flex flex-col gap-3 rounded-lg border border-border bg-surface p-5">
        <h2 className="font-display text-lg font-bold">{t('settings.exportTitle')}</h2>
        <p className="text-sm text-text-muted">{t('settings.exportText')}</p>
        <Button
          variant="secondary"
          size="sm"
          className="self-start"
          disabled={exporter.isPending}
          onClick={() => exporter.mutate()}
        >
          {t('settings.exportButton')}
        </Button>
      </section>

      <section className="flex flex-col gap-3 rounded-lg border border-danger/40 bg-surface p-5">
        <h2 className="font-display text-lg font-bold text-danger">{t('settings.deleteTitle')}</h2>
        <p className="text-sm text-text-muted">{t('settings.deleteText')}</p>
        <form
          className="flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (confirm && password) remover.mutate();
          }}
        >
          <label className="flex flex-col gap-1 text-sm">
            {t('auth.password')}
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-11 rounded-md border border-border bg-bg px-3"
            />
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={confirm}
              onChange={(e) => setConfirm(e.target.checked)}
            />
            {t('settings.deleteConfirm')}
          </label>
          {remover.isError && (
            <p role="alert" className="text-sm text-danger">
              {remover.error instanceof ApiError && remover.error.code === 'INVALID_PASSWORD'
                ? t('settings.wrongPassword')
                : t('common.loadError')}
            </p>
          )}
          <button
            type="submit"
            disabled={!confirm || !password || remover.isPending}
            className="h-9 self-start rounded-md bg-danger px-3 text-sm font-semibold text-white disabled:opacity-50"
          >
            {t('settings.deleteButton')}
          </button>
        </form>
      </section>
    </main>
  );
}

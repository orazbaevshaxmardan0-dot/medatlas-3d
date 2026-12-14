import { useMutation } from '@tanstack/react-query';
import { type FormEvent, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Button } from '@/components/ui/button';
import { type User, useAuthStore } from '@/features/auth/store';
import { setLocale } from '@/lib/i18n';

import { updateProfile } from './api';

const FIELD = 'h-11 rounded-md border border-border bg-bg px-3';

/** Profile: name, language, course and faculty (PRD US-204). */
export function ProfileForm({ user }: { user: User }) {
  const { t } = useTranslation();
  const setUser = useAuthStore((s) => s.setUser);
  const [fullName, setFullName] = useState(user.full_name);
  const [locale, setLoc] = useState<'uz' | 'en'>(user.locale === 'en' ? 'en' : 'uz');
  const [course, setCourse] = useState(user.course_year ? String(user.course_year) : '');
  const [faculty, setFaculty] = useState(user.faculty ?? '');
  const save = useMutation({
    mutationFn: () =>
      updateProfile({
        full_name: fullName.trim(),
        locale,
        course_year: course ? Number(course) : null,
        faculty: faculty.trim() || null,
      }),
    onSuccess: (updated) => {
      setUser(updated);
      setLocale(locale);
    },
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };
  return (
    <form onSubmit={submit} className="flex flex-col gap-3">
      <label className="flex flex-col gap-1 text-sm">
        {t('auth.fullName')}
        <input
          className={FIELD}
          value={fullName}
          minLength={2}
          maxLength={120}
          required
          autoComplete="name"
          onChange={(e) => setFullName(e.target.value)}
        />
      </label>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1 text-sm">
          {t('settings.language')}
          <select
            className={FIELD}
            value={locale}
            onChange={(e) => setLoc(e.target.value as 'uz' | 'en')}
          >
            <option value="uz">Oʻzbekcha</option>
            <option value="en">English</option>
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {t('settings.course')}
          <select className={FIELD} value={course} onChange={(e) => setCourse(e.target.value)}>
            <option value="">—</option>
            {[1, 2, 3, 4, 5, 6, 7].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className="flex flex-col gap-1 text-sm">
        {t('settings.faculty')}
        <input
          className={FIELD}
          value={faculty}
          maxLength={120}
          onChange={(e) => setFaculty(e.target.value)}
        />
      </label>
      <div className="flex items-center gap-3">
        <Button type="submit" size="sm" disabled={save.isPending || fullName.trim().length < 2}>
          {t('settings.saveProfile')}
        </Button>
        {save.isSuccess && (
          <span role="status" className="text-sm text-success">
            {t('settings.saved')}
          </span>
        )}
        {save.isError && (
          <span role="alert" className="text-sm text-danger">
            {t('common.loadError')}
          </span>
        )}
      </div>
    </form>
  );
}

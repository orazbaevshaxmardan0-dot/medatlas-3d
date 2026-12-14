import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { ApiError } from '@/lib/api';

const KNOWN_CODES = new Set([
  'AUTH_INVALID_CREDENTIALS',
  'EMAIL_TAKEN',
  'RATE_LIMITED',
  'TOKEN_INVALID',
]);

/** Map an API problem to a translated message (never shows raw server text). */
export function useErrorMessage(): (error: unknown) => string {
  const { t } = useTranslation();
  return (error) => {
    if (error instanceof ApiError) {
      if (error.code && KNOWN_CODES.has(error.code)) return t(`auth.errors.${error.code}`);
      if (error.status === 422) return t('auth.errors.validation');
    }
    return t('auth.errors.generic');
  };
}

export function preventing(handler: () => void | Promise<void>) {
  return (e: FormEvent) => {
    e.preventDefault();
    void handler();
  };
}

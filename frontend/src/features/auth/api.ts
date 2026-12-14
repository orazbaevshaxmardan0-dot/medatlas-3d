import { apiFetch } from '@/lib/api';

import { type AuthResponse, useAuthStore } from './store';

export interface RegisterInput {
  full_name: string;
  email: string;
  password: string;
  locale: 'uz' | 'en';
  accepted_terms: true;
}

export async function register(input: RegisterInput): Promise<AuthResponse> {
  const res = await apiFetch<AuthResponse>('/auth/register', {
    method: 'POST',
    body: input,
    anonymous: true,
  });
  useAuthStore.getState().setSession(res);
  return res;
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  const res = await apiFetch<AuthResponse>('/auth/login', {
    method: 'POST',
    body: { email, password },
    anonymous: true,
  });
  useAuthStore.getState().setSession(res);
  return res;
}

export async function logout(): Promise<void> {
  try {
    await apiFetch<undefined>('/auth/logout', { method: 'POST', anonymous: true });
  } finally {
    useAuthStore.getState().clear();
  }
}

export async function verifyEmail(token: string): Promise<void> {
  await apiFetch<undefined>('/auth/verify-email', {
    method: 'POST',
    body: { token },
    anonymous: true,
  });
}

export function forgotPassword(email: string): Promise<{ message: string }> {
  return apiFetch('/auth/forgot-password', { method: 'POST', body: { email }, anonymous: true });
}

export async function resetPassword(token: string, password: string): Promise<void> {
  await apiFetch<undefined>('/auth/reset-password', {
    method: 'POST',
    body: { token, password },
    anonymous: true,
  });
}

/** Token from an email link: `/verify-email#token=...` (the fragment never reaches servers). */
export function tokenFromHash(hash: string): string | null {
  const value = new URLSearchParams(hash.replace(/^#/, '')).get('token');
  return value && /^[A-Za-z0-9_-]{10,200}$/.test(value) ? value : null;
}

/** Only same-site relative paths are allowed after login (no open redirects). */
export function safeNext(value: string | null): string {
  return value?.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\')
    ? value
    : '/explorer';
}

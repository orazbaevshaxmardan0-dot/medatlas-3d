import type { User } from '@/features/auth/store';
import { apiFetch } from '@/lib/api';

export const exportMyData = () => apiFetch<Record<string, unknown>>('/me/export');

export const deleteMyAccount = (password: string) =>
  apiFetch<undefined>('/me', { method: 'DELETE', body: { password } });

export const reportError = (
  entityType: 'structure' | 'translation' | 'question' | 'ai_message',
  entityId: string,
  comment: string,
) =>
  apiFetch<undefined>('/feedback', {
    method: 'POST',
    body: { entity_type: entityType, entity_id: entityId, comment },
  });

export interface ProfileUpdate {
  full_name?: string;
  locale?: 'uz' | 'en';
  course_year?: number | null;
  faculty?: string | null;
}

export const updateProfile = (body: ProfileUpdate) =>
  apiFetch<User>('/me', { method: 'PATCH', body });

export type ProductCategory = 'bug' | 'idea' | 'content' | 'praise' | 'other';

export const sendProductFeedback = (body: {
  category: ProductCategory;
  rating: number | null;
  message: string;
  page: string;
}) => apiFetch<undefined>('/feedback/product', { method: 'POST', body });

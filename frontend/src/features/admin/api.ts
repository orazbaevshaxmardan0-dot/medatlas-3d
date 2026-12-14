import type { Role, User } from '@/features/auth/store';
import { apiDownload, apiFetch } from '@/lib/api';

export type ContentStatus = 'draft' | 'in_review' | 'changes_requested' | 'approved' | 'archived';
export type EntityType = 'translation' | 'question' | 'reference';
export type Action = 'submit' | 'approve' | 'request_changes' | 'archive';

export interface Page<T> {
  items: T[];
  total: number;
}

export interface ReviewItem {
  entity_type: EntityType;
  entity_id: string;
  title: string;
  locale: string | null;
  status: ContentStatus;
  submitted_by: string | null;
  submitted_at: string;
}

export interface AdminQuestion {
  id: string;
  type: string;
  structure_id: string | null;
  structure_code: string | null;
  difficulty: number;
  prompt: Record<string, string>;
  explanation: Record<string, string> | null;
  answers: { id: string; content: Record<string, string>; is_correct: boolean }[];
  match_pairs: { id: string; left: Record<string, string>; right: Record<string, string> }[] | null;
  status: ContentStatus;
  is_demo: boolean;
  version: number;
  updated_by: string | null;
}

export interface FeedbackItem {
  id: string;
  entity_type: string;
  entity_id: string;
  comment: string;
  status: 'open' | 'resolved' | 'rejected';
  resolution_note: string | null;
  created_at: string;
}

export interface AuditLog {
  id: number;
  actor_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  created_at: string;
}

const qs = (params: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(params)
      .filter(([, v]) => v !== undefined && v !== '')
      .map(([k, v]) => [k, String(v)]),
  ).toString();

export const getQueue = () => apiFetch<Page<ReviewItem>>('/admin/review-queue?page_size=100');

export const transition = (type: EntityType, id: string, action: Action, comment?: string) =>
  apiFetch<{ status: ContentStatus }>(`/admin/workflow/${type}/${id}/${action}`, {
    method: 'POST',
    body: comment ? { comment } : {},
  });

export const getQuestions = (status: string, page: number) =>
  apiFetch<Page<AdminQuestion>>(`/admin/questions?${qs({ status, page, page_size: 20 })}`);

export const getFeedback = (status: string) =>
  apiFetch<Page<FeedbackItem>>(`/admin/feedback?${qs({ status, page_size: 100 })}`);

export const resolveFeedback = (id: string, status: 'resolved' | 'rejected') =>
  apiFetch<FeedbackItem>(`/admin/feedback/${id}`, { method: 'PATCH', body: { status } });

export const getUsers = (q: string) => apiFetch<Page<User>>(`/admin/users?${qs({ q })}`);

export const patchUser = (id: string, body: { roles?: Role[]; is_active?: boolean }) =>
  apiFetch<User>(`/admin/users/${id}`, { method: 'PATCH', body });

export const getAudit = () => apiFetch<Page<AuditLog>>('/admin/audit-logs?page_size=50');

// ── Phase 10: content admin (US-801, US-804..807) and pilot feedback

export type Localized = { uz: string; en: string };

export interface AdminStructure {
  id: string;
  code: string;
  latin_name: string;
  side: string;
  region: string;
  group: string;
  is_demo: boolean;
  translations: { locale: string; name: string; status: ContentStatus }[];
}

export interface StructurePatch {
  latin_name?: string;
  fma_id?: number | null;
  group?: string;
  is_demo?: boolean;
}

export interface Reference {
  id: string;
  title: string;
  authors: string | null;
  publisher: string | null;
  year: number | null;
  edition: string | null;
  url: string | null;
  license: string | null;
  is_open_license: boolean;
  status: ContentStatus;
  structure_count: number;
  document_count: number;
}

export type ReferenceWrite = Omit<
  Reference,
  'id' | 'status' | 'structure_count' | 'document_count'
>;

export interface StructureReference {
  reference_id: string;
  title: string;
  pages: string | null;
}

export type QuestionKind = 'single' | 'multi' | 'find_in_3d' | 'match';

export interface QuestionBody {
  type: QuestionKind;
  structure_id: string | null;
  difficulty: number;
  prompt: Localized;
  explanation: Localized | null;
  answers: { id?: string; content: Localized; is_correct: boolean }[];
  match_pairs: { id?: string; left: Localized; right: Localized }[];
  is_demo: boolean;
}

export interface AdminModel {
  id: string;
  code: string;
  version: string;
  region: string;
  is_current: boolean;
  source_name: string;
  source_url: string | null;
  license: string;
  attribution_text: string;
  commercial_use_ok: boolean;
  review_status: ContentStatus;
  is_demo_allowed: boolean;
  files: { lod_level: number; size_bytes: number; triangles: number }[];
  mapped_meshes: number;
  region_structures: number;
  structures_without_mesh: string[];
  mappings: {
    mesh_key: string;
    structure_id: string;
    structure_code: string;
    latin_name: string;
  }[];
}

export interface KnowledgeStatus {
  documents: number;
  chunks: number;
  last_indexed_at: string | null;
  embedding_model: string;
  sources: string[];
}

export interface ReindexResult {
  documents: number;
  embedded: number;
  unchanged: number;
  chunks: number;
  new_links: number;
}

export type ProductCategory = 'bug' | 'idea' | 'content' | 'praise' | 'other';

export interface ProductFeedbackItem {
  id: string;
  category: ProductCategory;
  rating: number | null;
  message: string;
  page: string | null;
  locale: string | null;
  status: 'open' | 'resolved' | 'rejected';
  created_at: string;
}

export interface ProductFeedbackPage extends Page<ProductFeedbackItem> {
  summary: {
    total: number;
    open: number;
    rated: number;
    average_rating: number | null;
    by_category: Partial<Record<ProductCategory, number>>;
  };
}

export const getStructures = (q: string, page: number, pageSize = 20) =>
  apiFetch<Page<AdminStructure>>(`/admin/structures?${qs({ q, page, page_size: pageSize })}`);

export const patchStructure = (id: string, body: StructurePatch) =>
  apiFetch<AdminStructure>(`/admin/structures/${id}`, { method: 'PATCH', body });

export const getStructureReferences = (id: string) =>
  apiFetch<StructureReference[]>(`/admin/structures/${id}/references`);

export const putStructureReferences = (
  id: string,
  items: { reference_id: string; pages: string | null }[],
) =>
  apiFetch<StructureReference[]>(`/admin/structures/${id}/references`, {
    method: 'PUT',
    body: { items },
  });

export const getReferences = (q = '') =>
  apiFetch<Page<Reference>>(`/admin/references?${qs({ q, page_size: 100 })}`);

export const saveReference = (body: ReferenceWrite, id?: string) =>
  apiFetch<Reference>(id ? `/admin/references/${id}` : '/admin/references', {
    method: id ? 'PUT' : 'POST',
    body,
  });

export const deleteReference = (id: string) =>
  apiFetch<undefined>(`/admin/references/${id}`, { method: 'DELETE' });

export const saveQuestion = (body: QuestionBody, id?: string) =>
  apiFetch<AdminQuestion>(id ? `/admin/questions/${id}` : '/admin/questions', {
    method: id ? 'PUT' : 'POST',
    body,
  });

export const getModels = () => apiFetch<AdminModel[]>('/admin/models');

export const putMapping = (modelId: string, meshKey: string, structureId: string) =>
  apiFetch<AdminModel>(`/admin/models/${modelId}/mappings/${encodeURIComponent(meshKey)}`, {
    method: 'PUT',
    body: { structure_id: structureId },
  });

export const getKnowledge = () => apiFetch<KnowledgeStatus>('/admin/knowledge');

export const reindexKnowledge = () =>
  apiFetch<ReindexResult>('/admin/knowledge/reindex', { method: 'POST' });

export const getProductFeedback = (status: string, category: string) =>
  apiFetch<ProductFeedbackPage>(
    `/admin/product-feedback?${qs({ status, category, page_size: 100 })}`,
  );

export const resolveProductFeedback = (id: string, status: 'resolved' | 'rejected') =>
  apiFetch<ProductFeedbackItem>(`/admin/product-feedback/${id}`, {
    method: 'PATCH',
    body: { status },
  });

export const exportProductFeedback = () => apiDownload('/admin/product-feedback/export.csv');

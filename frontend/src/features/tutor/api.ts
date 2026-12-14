import { apiFetch, apiStream, type ServerEvent } from '@/lib/api';

export type Level = 'basic' | 'intermediate' | 'advanced';
export type Refusal = 'no_context' | 'clinical' | 'off_topic';

export interface Quota {
  limit: number;
  used: number;
  resets_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  structure_id: string | null;
  level: Level;
  created_at: string;
}

export interface Citation {
  index: number;
  reference: {
    id: string;
    title: string;
    authors: string | null;
    year: number | null;
    edition: string | null;
    url: string | null;
    license: string | null;
  };
  structure_id: string | null;
  snippet: string;
  review_status: 'approved' | 'draft';
}

export interface ProblemData {
  code?: string;
  detail?: string;
}

/** Events of POST /ai/conversations/{id}/messages (SRS AI-03). */
export type TutorEvent =
  | { event: 'meta'; data: { message_id: string } }
  | { event: 'delta'; data: { text: string } }
  | { event: 'citations'; data: { items: Citation[] } }
  | { event: 'done'; data: { grounded: boolean | null; refusal: Refusal | null } }
  | { event: 'error'; data: ProblemData };

export const getQuota = () => apiFetch<Quota>('/ai/quota');

export const createConversation = (structureId: string | null, level: Level) =>
  apiFetch<Conversation>('/ai/conversations', {
    method: 'POST',
    body: { structure_id: structureId, level },
  });

export function askTutor(
  conversationId: string,
  body: { content: string; structure_id: string | null; locale: string },
  onEvent: (event: TutorEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  return apiStream(
    `/ai/conversations/${conversationId}/messages`,
    body,
    (e: ServerEvent) => {
      onEvent(e as TutorEvent);
    },
    signal,
  );
}

export const sendFeedback = (messageId: string, rating: 'up' | 'down') =>
  apiFetch<undefined>(`/ai/messages/${messageId}/feedback`, {
    method: 'POST',
    body: { rating },
  });

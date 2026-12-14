import type { Citation, Refusal, TutorEvent } from './api';

export interface ChatMessage {
  key: string;
  role: 'user' | 'assistant';
  text: string;
  id?: string;
  citations?: Citation[];
  refusal?: Refusal | null;
  grounded?: boolean | null;
  error?: string;
  pending?: boolean;
  rated?: 'up' | 'down' | undefined;
}

/** Apply one stream event to the assistant message being written. */
export function applyEvent(message: ChatMessage, e: TutorEvent): ChatMessage {
  switch (e.event) {
    case 'meta':
      return { ...message, id: e.data.message_id };
    case 'delta':
      return { ...message, text: message.text + e.data.text };
    case 'citations':
      return { ...message, citations: e.data.items };
    case 'done':
      return { ...message, refusal: e.data.refusal, grounded: e.data.grounded, pending: false };
    case 'error':
      // A failed or declined answer: partial text is dropped.
      return { ...message, text: '', error: e.data.code ?? 'AI_ERROR', pending: false };
  }
}

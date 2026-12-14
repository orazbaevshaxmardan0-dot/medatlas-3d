/**
 * Minimal typed API client. Errors follow RFC 9457 problem+json (SRS BE-03).
 * Auth: access token from memory as `Authorization: Bearer`; on 401 the client refreshes
 * once via the httpOnly refresh cookie (SRS AU-02..AU-05) and retries.
 */

import { type AuthResponse, useAuthStore } from '@/features/auth/store';

export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

export interface Problem {
  type: string;
  title: string;
  status: number;
  code?: string;
  detail?: string;
  instance?: string;
  request_id?: string | null;
  errors?: { loc: (string | number)[]; msg: string }[];
}

export class ApiError extends Error {
  readonly status: number;
  readonly problem: Problem | null;

  constructor(status: number, problem: Problem | null) {
    super(problem?.detail ?? problem?.title ?? `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.problem = problem;
  }

  get code(): string | undefined {
    return this.problem?.code;
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  signal?: AbortSignal;
  /** Treat these non-2xx statuses as data instead of errors (e.g. 503 from /ready). */
  acceptStatuses?: number[];
  /** Skip the bearer token and the refresh-on-401 retry (used by /auth endpoints). */
  anonymous?: boolean;
}

async function send(path: string, options: RequestOptions, token: string | null) {
  const { method = 'GET', body, signal } = options;
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  const init: RequestInit = { method, headers, credentials: 'include' };
  if (body !== undefined) init.body = JSON.stringify(body);
  if (signal) init.signal = signal;
  return fetch(`${API_BASE_URL}${path}`, init);
}

async function toError(res: Response): Promise<ApiError> {
  let problem: Problem | null = null;
  const type = res.headers.get('content-type') ?? '';
  if (type.includes('json')) {
    problem = (await res.json().catch(() => null)) as Problem | null;
  }
  return new ApiError(res.status, problem);
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { acceptStatuses = [], anonymous = false } = options;
  const token = anonymous ? null : useAuthStore.getState().accessToken;
  let res = await send(path, options, token);

  if (res.status === 401 && token) {
    // Access token expired: refresh once, then retry with the new token.
    const refreshed = await refreshSession();
    if (refreshed) res = await send(path, options, refreshed);
  }

  if (!res.ok && !acceptStatuses.includes(res.status)) throw await toError(res);
  // 204, or 201 without a body (e.g. POST /feedback)
  if (res.status === 204 || !(res.headers.get('content-type') ?? '').includes('json')) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

/** Authenticated download (e.g. CSV export): the bearer token rules out a plain link. */
export async function apiDownload(path: string): Promise<Blob> {
  const token = useAuthStore.getState().accessToken;
  let res = await send(path, {}, token);
  if (res.status === 401 && token) {
    const refreshed = await refreshSession();
    if (refreshed) res = await send(path, {}, refreshed);
  }
  if (!res.ok) throw await toError(res);
  return res.blob();
}

/** Save a Blob as a file through a temporary link. */
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export interface ServerEvent {
  event: string;
  data: unknown;
}

/** Incremental text/event-stream parser: feed chunks, get complete events back. */
export function createSseParser(): (chunk: string) => ServerEvent[] {
  let buffer = '';
  return (chunk) => {
    buffer += chunk.replace(/\r\n/g, '\n');
    const events: ServerEvent[] = [];
    let end = buffer.indexOf('\n\n');
    while (end !== -1) {
      const frame = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      let event = 'message';
      const data: string[] = [];
      for (const line of frame.split('\n')) {
        if (line.startsWith('event:')) event = line.slice(6).trim();
        else if (line.startsWith('data:')) data.push(line.slice(5).trimStart());
      }
      if (data.length > 0) {
        try {
          events.push({ event, data: JSON.parse(data.join('\n')) as unknown });
        } catch {
          events.push({ event, data: data.join('\n') });
        }
      }
      end = buffer.indexOf('\n\n');
    }
    return events;
  };
}

/**
 * POST that answers with Server-Sent Events (the AI tutor, SRS AI-03). EventSource cannot
 * POST or send a bearer token, so the stream is read from fetch. Errors before the stream
 * starts (401 after refresh, 403, 429, 422) are thrown as ApiError.
 */
export async function apiStream(
  path: string,
  body: unknown,
  onEvent: (event: ServerEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const options: RequestOptions = { method: 'POST', body, ...(signal && { signal }) };
  const token = useAuthStore.getState().accessToken;
  let res = await send(path, options, token);
  if (res.status === 401 && token) {
    const refreshed = await refreshSession();
    if (refreshed) res = await send(path, options, refreshed);
  }
  if (!res.ok) throw await toError(res);
  if (!res.body) throw new ApiError(res.status, null);

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  const parse = createSseParser();
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    for (const event of parse(value)) onEvent(event);
  }
}

let inFlight: Promise<string | null> | null = null;

async function doRefresh(): Promise<string | null> {
  try {
    const res = await send('/auth/refresh', { method: 'POST' }, null);
    if (!res.ok) {
      useAuthStore.getState().clear();
      return null;
    }
    const data = (await res.json()) as AuthResponse;
    useAuthStore.getState().setSession(data);
    return data.access_token;
  } catch {
    // Network error: keep the current state, the user is not logged out by a blip.
    if (useAuthStore.getState().status === 'unknown') useAuthStore.getState().clear();
    return null;
  }
}

/**
 * Rotate the refresh cookie and store a new access token. Refresh tokens are single-use and a
 * replay revokes the whole session (SRS AU-04), so concurrent refreshes must never send the
 * same cookie twice: calls are de-duplicated in this tab and serialised across tabs with the
 * Web Locks API where available.
 */
export function refreshSession(): Promise<string | null> {
  inFlight ??= (
    typeof navigator !== 'undefined' && 'locks' in navigator
      ? navigator.locks.request('ma-auth-refresh', doRefresh)
      : doRefresh()
  ).finally(() => {
    inFlight = null;
  });
  return inFlight;
}

/** TanStack Query retry policy: client errors (4xx) are final, others get up to 3 tries. */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (error instanceof ApiError && error.status >= 400 && error.status < 500) return false;
  return failureCount < 3;
}

/** One fetch wrapper for the whole app. The session is an HttpOnly cookie, so no token is handled here. */

import { apiUrl } from '../lib/config';

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

/** A busy server is better served by an honest message than by a spinner that never ends. */
const TOO_LONG_MS = 20_000;

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  /** Sent as JSON, except a Blob, which is sent as it is. */
  body?: unknown;
  signal?: AbortSignal;
}

async function errorFrom(response: Response): Promise<ApiError> {
  const data: unknown = await response.json().catch(() => null);
  if (data && typeof data === 'object') {
    const { code, message, detail } = data as Record<string, unknown>;
    if (typeof code === 'string' && typeof message === 'string') {
      return new ApiError(code, message, response.status);
    }
    if (detail && response.status === 422) {
      return new ApiError('VALIDATION', 'Some details were not accepted.', response.status);
    }
  }
  return new ApiError('SERVER', 'The server could not answer.', response.status);
}

/** For streams, which may stay open as long as they like. Everything else uses `request`. */
export async function send(path: string, options: RequestOptions = {}): Promise<Response> {
  const { method = 'GET', body, signal } = options;
  const isJson = body !== undefined && !(body instanceof Blob);
  let response: Response;
  try {
    response = await fetch(apiUrl(path), {
      method,
      signal,
      credentials: 'include',
      headers: isJson ? { 'Content-Type': 'application/json' } : undefined,
      body: isJson ? JSON.stringify(body) : (body as Blob | undefined),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError('NETWORK', 'Could not reach the server.', 0);
  }
  if (!response.ok) throw await errorFrom(response);
  return response;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const late = AbortSignal.timeout(TOO_LONG_MS);
  const signal = options.signal ? AbortSignal.any([options.signal, late]) : late;
  try {
    const response = await send(path, { ...options, signal });
    return (response.status === 204 ? undefined : await response.json()) as T;
  } catch (error) {
    const answered = error instanceof ApiError && error.status > 0;
    if (late.aborted && !options.signal?.aborted && !answered) throw new ApiError('SLOW', 'The server took too long.', 0);
    throw error;
  }
}

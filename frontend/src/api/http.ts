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

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  signal?: AbortSignal;
}

export async function errorFrom(response: Response): Promise<ApiError> {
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

export async function send(path: string, options: RequestOptions = {}): Promise<Response> {
  const { method = 'GET', body, signal } = options;
  let response: Response;
  try {
    response = await fetch(apiUrl(path), {
      method,
      signal,
      credentials: 'include',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError('NETWORK', 'Could not reach the server.', 0);
  }
  if (!response.ok) throw await errorFrom(response);
  return response;
}

export async function request<T>(path: string, options?: RequestOptions): Promise<T> {
  const response = await send(path, options);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

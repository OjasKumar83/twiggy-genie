import { ApiError, errorFrom, send } from './http';
import { readSse } from './sse';
import type { Cart, Order } from './types';

export interface ChatPreview {
  cart: Cart;
  delivery_address: string;
  eta_minutes: number;
  warnings: string[];
  second_ask: boolean;
}

export type ChatEvent =
  | { type: 'tool_start'; data: { id: string; tool: string; label: string } }
  | { type: 'tool_end'; data: { id: string; ok: boolean; summary: string } }
  | { type: 'text'; data: { delta: string } }
  | { type: 'cart'; data: Cart }
  | { type: 'preview'; data: ChatPreview }
  | { type: 'order'; data: Order }
  | { type: 'error'; data: { message: string } }
  | { type: 'done'; data: Record<string, never> };

export interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
}

const EVENT_TYPES = new Set<string>([
  'tool_start',
  'tool_end',
  'text',
  'cart',
  'preview',
  'order',
  'error',
  'done',
]);

export const IS_MOCK_CHAT = import.meta.env.VITE_MOCK_CHAT === '1';

/** The mock is imported only when switched on, so it never ships in a normal build. */
const mock = () => import('./chatMock');

export interface ChatHistory {
  messages: ChatMessage[];
  /** A bill still waiting for a yes. */
  preview: ChatPreview | null;
}

export async function getHistory(): Promise<ChatHistory> {
  if (IS_MOCK_CHAT) return (await mock()).mockHistory();
  const response = await send('/api/chat');
  return (await response.json()) as ChatHistory;
}

export async function resetChat(): Promise<void> {
  if (IS_MOCK_CHAT) return (await mock()).mockReset();
  await send('/api/chat', { method: 'DELETE' });
}

export async function* streamChat(message: string, signal: AbortSignal): AsyncGenerator<ChatEvent> {
  let response: Response;
  if (IS_MOCK_CHAT) {
    response = (await mock()).mockChat(message);
    if (!response.ok) throw await errorFrom(response);
  } else {
    response = await send('/api/chat', { method: 'POST', body: { message }, signal });
  }
  if (!response.body) throw new ApiError('SERVER', 'Genie sent no reply.', response.status);

  for await (const { event, data } of readSse(response.body)) {
    if (signal.aborted) return;
    if (!EVENT_TYPES.has(event)) continue;
    yield { type: event, data: JSON.parse(data) } as ChatEvent;
  }
}

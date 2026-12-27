import { ENDPOINTS } from './endpoints';
import { ApiError, request, send } from './http';
import { readSse } from './sse';
import type { Cart, Order, VegType } from './types';

export interface ChatPreview {
  cart: Cart;
  delivery_address: string;
  eta_minutes: number;
  warnings: string[];
  second_ask: boolean;
}

/** A numbered dish to pick by tapping it or by saying "the second one". */
export interface DishOption {
  number: number;
  dish_id: string;
  name: string;
  price: number;
  veg_type: VegType;
  spice_level: number;
  rating: number;
  eta_minutes: number;
  restaurant: string;
  /** Such as "Best price". */
  badge?: string;
}

/** What Genie keeps in mind for this chat. */
export interface GenieMemory {
  limit: number | null;
  avoid: string[];
  notes: string[];
}

export type ChatEvent =
  | { type: 'tool_start'; data: { id: string; tool: string; label: string } }
  | { type: 'tool_end'; data: { id: string; ok: boolean; summary: string } }
  | { type: 'text'; data: { delta: string } }
  | { type: 'cart'; data: Cart }
  | { type: 'preview'; data: ChatPreview }
  | { type: 'order'; data: Order }
  | { type: 'options'; data: { title: string; dishes: DishOption[] } }
  | { type: 'suggestions'; data: { chips: string[] } }
  | { type: 'memory'; data: GenieMemory }
  | { type: 'profile'; data: { diet: string; allergens: string[] } }
  | { type: 'error'; data: { message: string } }
  | { type: 'done'; data: Record<string, never> };

export interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  options?: DishOption[];
  order?: Order | null;
}

const EVENT_TYPES = new Set<string>([
  'tool_start',
  'tool_end',
  'text',
  'cart',
  'preview',
  'order',
  'options',
  'suggestions',
  'memory',
  'profile',
  'error',
  'done',
]);

interface ChatHistory {
  messages: ChatMessage[];
  /** A bill still waiting for a yes. */
  preview: ChatPreview | null;
  suggestions: string[];
  memory: GenieMemory;
}

export async function getHistory(): Promise<ChatHistory> {
  const response = await send(ENDPOINTS.chat);
  return (await response.json()) as ChatHistory;
}

export async function resetChat(): Promise<void> {
  await send(ENDPOINTS.chat, { method: 'DELETE' });
}

/** The words in a recording. Empty if nobody spoke. */
export async function hear(clip: Blob, language: 'en' | 'hi', signal: AbortSignal): Promise<string> {
  const heard = await request<{ text: string }>(ENDPOINTS.voice(language), { method: 'POST', body: clip, signal });
  return heard.text;
}

/** `dishId` is set when the message is a tap on a dish card. */
export async function* streamChat(
  message: string,
  signal: AbortSignal,
  dishId?: string,
): AsyncGenerator<ChatEvent> {
  const body = { message, dish_id: dishId ?? null };
  const response = await send(ENDPOINTS.chat, { method: 'POST', body, signal });
  if (!response.body) throw new ApiError('SERVER', 'Genie sent no reply.', response.status);

  for await (const { event, data } of readSse(response.body)) {
    if (signal.aborted) return;
    if (!EVENT_TYPES.has(event)) continue;
    yield { type: event, data: JSON.parse(data) } as ChatEvent;
  }
}

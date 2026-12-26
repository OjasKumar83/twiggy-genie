/**
 * A scripted stand-in for Genie (VITE_MOCK_CHAT=1). It speaks the same event stream as POST /api/chat and
 * drives the real menus, cart and orders, so the screens can be built before the agent exists.
 */

import { plural } from '../lib/format';
import { addItem, getCart, previewOrder } from './cart';
import type { ChatEvent, ChatMessage } from './chat';
import { ApiError } from './http';
import { placeOrder } from './orders';
import { searchRestaurants } from './restaurants';
import type { Preview } from './types';

const HISTORY_KEY = 'twiggy-mock-chat';
/** Words people use that are not part of a dish's name. */
const NOT_NAMES = new Set('veg nonveg spicy mild jain under below something some want food please the and for with'.split(' '));
let pendingConfirmation: string | null = null;
/** Shown again on a second ask. */
let lastPreview: Preview | null = null;

export function mockHistory(): ChatMessage[] {
  return JSON.parse(sessionStorage.getItem(HISTORY_KEY) ?? '[]') as ChatMessage[];
}

export function mockReset(): void {
  pendingConfirmation = null;
  sessionStorage.removeItem(HISTORY_KEY);
}

function remember(message: ChatMessage) {
  sessionStorage.setItem(HISTORY_KEY, JSON.stringify([...mockHistory(), message]));
}

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function* say(text: string): AsyncGenerator<ChatEvent> {
  remember({ role: 'assistant', text });
  for (const delta of text.match(/\S+\s*/g) ?? []) {
    await pause(25);
    yield { type: 'text', data: { delta } };
  }
}

const asPreview = (preview: Preview, secondAsk: boolean): ChatEvent => ({
  type: 'preview',
  data: {
    cart: preview.cart,
    delivery_address: preview.delivery_address,
    eta_minutes: preview.eta_minutes,
    warnings: preview.warnings,
    second_ask: secondAsk,
  },
});

async function* confirm(): AsyncGenerator<ChatEvent> {
  const id = pendingConfirmation;
  if (!id) return yield* say('There is no bill waiting. Say “show my bill” first.');
  pendingConfirmation = null;
  yield { type: 'tool_start', data: { id: 'place', tool: 'place_order', label: 'Placing your order' } };
  const result = await placeOrder(id);
  if (result.result === 'second_confirmation_required') {
    pendingConfirmation = result.confirmation_id;
    yield { type: 'tool_end', data: { id: 'place', ok: true, summary: 'Not placed yet' } };
    yield* say('This is a bigger order than usual, so I have not placed it. Please check once more.');
    if (lastPreview) yield asPreview(lastPreview, true);
    return;
  }
  yield { type: 'tool_end', data: { id: 'place', ok: true, summary: 'Order placed' } };
  if (result.order) yield { type: 'order', data: result.order };
  yield { type: 'cart', data: await getCart() };
  yield* say('Done! Your order is in. You can follow it from the card above.');
}


async function* bill(): AsyncGenerator<ChatEvent> {
  yield { type: 'tool_start', data: { id: 'preview', tool: 'preview_order', label: 'Adding up your bill' } };
  lastPreview = await previewOrder();
  pendingConfirmation = lastPreview.confirmation_id;
  yield { type: 'tool_end', data: { id: 'preview', ok: true, summary: 'Bill ready' } };
  yield* say('Here is your bill. Shall I order it?');
  yield asPreview(lastPreview, false);
}

async function* find(message: string): AsyncGenerator<ChatEvent> {
  yield { type: 'tool_start', data: { id: 'search', tool: 'search_restaurants', label: 'Looking through kitchens near you' } };
  const found = await searchRestaurants({ query: message.slice(0, 200), limit: 20 });
  // The search also matches restaurant names, so prefer a dish whose own name has one of the words.
  const words = message.toLowerCase().match(/[a-z]{3,}/g)?.filter((word) => !NOT_NAMES.has(word)) ?? [];
  const named = found.restaurants
    .flatMap((restaurant) => restaurant.matching_dishes.map((dish) => ({ restaurant, dish })))
    .find(({ dish }) => words.some((word) => dish.name.toLowerCase().includes(word)));
  const fallback = words.length ? undefined : found.restaurants[0];
  const place = named?.restaurant ?? fallback;
  const dish = named?.dish ?? fallback?.matching_dishes[0];
  yield {
    type: 'tool_end',
    data: { id: 'search', ok: Boolean(dish), summary: dish ? `Found ${plural(found.total_restaurants, 'place')}` : 'Nothing matched' },
  };
  if (!place || !dish) {
    return yield* say('I could not find that nearby. Try a dish name, like “masala dosa” or “veg biryani”.');
  }
  yield { type: 'tool_start', data: { id: 'add', tool: 'add_to_cart', label: `Adding ${dish.name}` } };
  const before = await getCart();
  const cart = await addItem(dish.dish_id, 1, true);
  yield { type: 'tool_end', data: { id: 'add', ok: true, summary: 'In your cart' } };
  yield { type: 'cart', data: cart };
  const replaced = before.items.length > 0 && before.restaurant_id !== place.restaurant_id;
  yield* say(
    `I added **${dish.name}** from ${place.name}, ₹${dish.price}. ` +
      (replaced ? 'I started a new cart, because one order can only come from one place. ' : '') +
      'Say “show my bill” when you are ready, or ask for something else.',
  );
}

async function* respond(message: string): AsyncGenerator<ChatEvent> {
  remember({ role: 'user', text: message });
  const text = message.toLowerCase();
  try {
    await pause(250);
    if (/^yes\b/.test(text)) yield* confirm();
    else if (/^change/.test(text)) {
      pendingConfirmation = null;
      yield* say('Sure. What should I change? You can ask for another dish, or edit the cart yourself.');
    } else if (/\b(bill|check ?out|order it|place (the |my )?order|that'?s (all|it))\b/.test(text)) yield* bill();
    else yield* find(message);
  } catch (error) {
    const reason = error instanceof ApiError ? error.message : 'Something went wrong.';
    yield { type: 'error', data: { message: reason } };
  }
  yield { type: 'done', data: {} };
}

export function mockChat(message: string): Response {
  const events = respond(message);
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    async pull(controller) {
      const { done, value } = await events.next();
      if (done) return controller.close();
      controller.enqueue(encoder.encode(`event: ${value.type}\ndata: ${JSON.stringify(value.data)}\n\n`));
    },
  });
  return new Response(stream, { headers: { 'Content-Type': 'text/event-stream' } });
}

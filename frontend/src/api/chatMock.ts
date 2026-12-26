/**
 * A scripted stand-in for Genie (VITE_MOCK_CHAT=1). It speaks the same event stream as POST /api/chat and
 * drives the real menus, cart and orders, so the screens can be built before the agent exists.
 */

import { plural } from '../lib/format';
import { addItem, getCart, previewOrder } from './cart';
import { friendlyError } from '../lib/messages';
import type { ChatEvent, ChatHistory, ChatMessage, ChatPreview } from './chat';
import { placeOrder } from './orders';
import { searchRestaurants } from './restaurants';
import type { Preview } from './types';

const HISTORY_KEY = 'twiggy-mock-chat';
const PENDING_KEY = 'twiggy-mock-chat-bill';
/** Words people use that are not part of a dish's name. */
const NOT_NAMES = new Set('veg nonveg spicy mild jain under below something some want food please the and for with'.split(' '));

/** The bill on screen, kept like the server keeps it: valid for the very next message only. */
interface Pending {
  id: string;
  preview: ChatPreview;
}

const read = <T>(key: string, otherwise: T): T => {
  const saved = sessionStorage.getItem(key);
  return saved ? (JSON.parse(saved) as T) : otherwise;
};
const keep = (pending: Pending) => sessionStorage.setItem(PENDING_KEY, JSON.stringify(pending));

export function mockHistory(): ChatHistory {
  return {
    messages: read<ChatMessage[]>(HISTORY_KEY, []),
    preview: read<Pending | null>(PENDING_KEY, null)?.preview ?? null,
  };
}

export function mockReset(): void {
  sessionStorage.removeItem(PENDING_KEY);
  sessionStorage.removeItem(HISTORY_KEY);
}

function remember(message: ChatMessage) {
  sessionStorage.setItem(HISTORY_KEY, JSON.stringify([...read<ChatMessage[]>(HISTORY_KEY, []), message]));
}

/** A rough copy of the server's rule: the whole message has to be agreement. */
const CLEAR_YES = /^\s*(yes|haan|हाँ|हां)([\s,]+(please|order|it|kar do|कर दो))*[\s.!।]*$/;

const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function* say(text: string): AsyncGenerator<ChatEvent> {
  remember({ role: 'assistant', text });
  for (const delta of text.match(/\S+\s*/g) ?? []) {
    await pause(25);
    yield { type: 'text', data: { delta } };
  }
}

const asPreview = (preview: Preview): ChatPreview => ({
  cart: preview.cart,
  delivery_address: preview.delivery_address,
  eta_minutes: preview.eta_minutes,
  warnings: preview.warnings,
  second_ask: false,
});

async function* confirm(pending: Pending): AsyncGenerator<ChatEvent> {
  yield { type: 'tool_start', data: { id: 'place', tool: 'place_order', label: 'Placing your order' } };
  const result = await placeOrder(pending.id);
  if (result.result === 'second_confirmation_required' && result.confirmation_id) {
    const again = { ...pending.preview, second_ask: true };
    keep({ id: result.confirmation_id, preview: again });
    yield { type: 'tool_end', data: { id: 'place', ok: false, summary: 'This one needs a second yes' } };
    yield* say(`I have not placed it yet. ${result.reasons.join(' ')} Please check once more.`);
    yield { type: 'preview', data: again };
    return;
  }
  yield { type: 'tool_end', data: { id: 'place', ok: true, summary: 'Order placed' } };
  if (result.order) yield { type: 'order', data: result.order };
  yield { type: 'cart', data: await getCart() };
  yield* say('Done! Your order is in. You can follow it from the card above.');
}

async function* bill(): AsyncGenerator<ChatEvent> {
  yield { type: 'tool_start', data: { id: 'preview', tool: 'preview_order', label: 'Preparing your bill' } };
  const preview = await previewOrder();
  const shown = asPreview(preview);
  keep({ id: preview.confirmation_id, preview: shown });
  yield { type: 'tool_end', data: { id: 'preview', ok: true, summary: 'Bill ready' } };
  yield* say('Here is your bill. Shall I order it?');
  yield { type: 'preview', data: shown };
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
  const pending = read<Pending | null>(PENDING_KEY, null);
  sessionStorage.removeItem(PENDING_KEY);
  try {
    await pause(250);
    if (CLEAR_YES.test(text) && pending) yield* confirm(pending);
    else if (/^change/.test(text)) {
      yield* say('Sure. What should I change? You can ask for another dish, or edit the cart yourself.');
    } else if (/\b(bill|check ?out|order it|place (the |my )?order|that'?s (all|it))\b/.test(text)) yield* bill();
    else yield* find(message);
  } catch (error) {
    const reason = friendlyError(error);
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

import { describe, expect, it } from 'vitest';
import type { ChatEvent } from '../../api/chat';
import { type ChatItem, chatReducer, openPreviewKey } from './chatReducer';

const run = (items: ChatItem[], ...events: ChatEvent[]) =>
  events.reduce((all, event) => chatReducer(all, { type: 'event', event }), items);

const preview: Extract<ChatEvent, { type: 'preview' }> = {
  type: 'preview',
  data: {
    cart: { restaurant_id: 'R001', restaurant_name: 'A', items: [], subtotal: 0, discount: 0, total: 0, currency: 'INR' },
    delivery_address: 'x',
    eta_minutes: 1,
    warnings: [],
    second_ask: false,
  },
};

describe('chatReducer', () => {
  it('joins streamed text and tracks tool steps', () => {
    const items = run(
      [],
      { type: 'tool_start', data: { id: '1', tool: 't', label: 'Searching' } },
      { type: 'tool_end', data: { id: '1', ok: true, summary: 'Found 2' } },
      { type: 'text', data: { delta: 'Hel' } },
      { type: 'text', data: { delta: 'lo' } },
      { type: 'done', data: {} },
    );
    expect(items).toMatchObject([
      { kind: 'tools', steps: [{ ok: true, summary: 'Found 2' }] },
      { kind: 'assistant', text: 'Hello' },
    ]);
  });

  it('marks an unfinished step as failed when the turn ends', () => {
    const items = run([], { type: 'tool_start', data: { id: '1', tool: 't', label: 'x' } }, { type: 'done', data: {} });
    expect(items[0]).toMatchObject({ steps: [{ ok: false }] });
  });

  it('closes a bill once the person answers', () => {
    const items = run([], preview);
    expect(openPreviewKey(items)).toBe(items[0]!.key);
    expect(openPreviewKey(chatReducer(items, { type: 'send', text: 'Yes, order' }))).toBeNull();
  });
});

describe('chat history', () => {
  it('brings back dish cards and placed orders', () => {
    const dish = { number: 1, dish_id: 'D1', name: 'Dosa', price: 1, veg_type: 'veg', spice_level: 1, rating: 4, eta_minutes: 9, restaurant: 'A' } as const;
    const items = chatReducer([], {
      type: 'history',
      messages: [{ role: 'user', text: 'dosa' }, { role: 'assistant', text: 'Which one?', options: [dish] }],
      preview: null,
    });
    expect(items.map((item) => item.kind)).toEqual(['user', 'options', 'assistant']);
  });

  it('brings back a bill that is still waiting, with its buttons', () => {
    const items = chatReducer([], {
      type: 'history',
      messages: [{ role: 'user', text: 'show my bill' }],
      preview: preview.data,
    });
    expect(items.map((item) => item.kind)).toEqual(['user', 'preview']);
    expect(openPreviewKey(items)).toBe(items[1]!.key);
  });
});

import type { ChatEvent, ChatMessage, ChatPreview, DishOption } from '../../api/chat';
import type { Order } from '../../api/types';

export interface ToolStep {
  id: string;
  label: string;
  ok?: boolean;
  summary?: string;
}

export type ChatItem = { key: number } & (
  | { kind: 'user' | 'assistant'; text: string }
  | { kind: 'tools'; steps: ToolStep[] }
  | { kind: 'preview'; preview: ChatPreview }
  | { kind: 'order'; order: Order }
  | { kind: 'options'; title: string; dishes: DishOption[] }
  | { kind: 'error'; message: string; retry: string | null }
);

type NewItem = ChatItem extends infer T ? (T extends ChatItem ? Omit<T, 'key'> : never) : never;

type ChatAction =
  | { type: 'history'; messages: ChatMessage[]; preview: ChatPreview | null }
  | { type: 'send'; text: string }
  | { type: 'event'; event: ChatEvent }
  | { type: 'fail'; message: string; retry: string | null }
  | { type: 'reset' };

const add = (items: ChatItem[], item: NewItem): ChatItem[] => [
  ...items,
  { ...item, key: (items.at(-1)?.key ?? 0) + 1 } as ChatItem,
];

const replaceLast = (items: ChatItem[], item: ChatItem) => [...items.slice(0, -1), item];

export function chatReducer(items: ChatItem[], action: ChatAction): ChatItem[] {
  switch (action.type) {
    case 'history': {
      const said = action.messages.reduce<ChatItem[]>((all, m) => {
        if (m.options?.length) all = add(all, { kind: 'options', title: 'Pick one', dishes: m.options });
        if (m.order) all = add(all, { kind: 'order', order: m.order });
        return m.text ? add(all, { kind: m.role, text: m.text }) : all;
      }, []);
      return action.preview ? add(said, { kind: 'preview', preview: action.preview }) : said;
    }
    case 'send':
      return add(items, { kind: 'user', text: action.text });
    case 'fail':
      return add(settle(items), { kind: 'error', message: action.message, retry: action.retry });
    case 'reset':
      return [];
    case 'event':
      return applyEvent(items, action.event);
  }
}

/** Steps still spinning when a turn ends did not finish. */
const settle = (items: ChatItem[]) =>
  items.map((item) =>
    item.kind === 'tools' && item.steps.some((step) => step.ok === undefined)
      ? { ...item, steps: item.steps.map((step) => ({ ...step, ok: step.ok ?? false })) }
      : item,
  );

function applyEvent(items: ChatItem[], event: ChatEvent): ChatItem[] {
  const last = items.at(-1);
  switch (event.type) {
    case 'tool_start': {
      const step = { id: event.data.id, label: event.data.label };
      return last?.kind === 'tools'
        ? replaceLast(items, { ...last, steps: [...last.steps, step] })
        : add(items, { kind: 'tools', steps: [step] });
    }
    case 'tool_end': {
      const { id, ok, summary } = event.data;
      // The newest unfinished step with this id, in case ids repeat between turns.
      const index = items.findLastIndex(
        (item) => item.kind === 'tools' && item.steps.some((step) => step.id === id && step.ok === undefined),
      );
      return items.map((item, i) =>
        i === index && item.kind === 'tools'
          ? { ...item, steps: item.steps.map((step) => (step.id === id ? { ...step, ok, summary } : step)) }
          : item,
      );
    }
    case 'text':
      return last?.kind === 'assistant'
        ? replaceLast(items, { ...last, text: last.text + event.data.delta })
        : add(items, { kind: 'assistant', text: event.data.delta });
    case 'preview':
      return add(items, { kind: 'preview', preview: event.data });
    case 'order':
      return add(items, { kind: 'order', order: event.data });
    case 'error':
      return add(settle(items), { kind: 'error', message: event.data.message, retry: null });
    case 'done':
      return settle(items);
    case 'options':
      return add(items, { kind: 'options', ...event.data });
    case 'cart':
    case 'suggestions':
    case 'memory':
    case 'profile':
      return items; // kept beside the conversation, see ChatProvider
  }
}

/** Only the newest bill can be answered, and only until something is said after it. */
export function openPreviewKey(items: ChatItem[]): number | null {
  for (let i = items.length - 1; i >= 0; i--) {
    const item = items[i]!;
    if (item.kind === 'preview') return item.key;
    if (item.kind === 'user' || item.kind === 'order') return null;
  }
  return null;
}

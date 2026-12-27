import { useQueryClient } from '@tanstack/react-query';
import { createContext, type ReactNode, use, useCallback, useMemo, useReducer, useRef, useState } from 'react';
import { type GenieMemory, getHistory, resetChat, streamChat } from '../../api/chat';
import { friendlyError } from '../../lib/messages';
import { cartKey } from '../cart/useCart';
import { ordersKey, storeOrder } from '../orders/useOrders';
import { type ChatItem, chatReducer } from './chatReducer';

interface ChatValue {
  items: ChatItem[];
  busy: boolean;
  /** Quick replies for the newest message. */
  suggestions: string[];
  memory: GenieMemory;
  history: 'idle' | 'loading' | 'ready' | 'failed';
  historyError: unknown;
  load: () => void;
  send: (message: string, dishId?: string) => void;
  reset: () => Promise<void>;
}

const NOTHING: GenieMemory = { limit: null, avoid: [], notes: [] };

const ChatContext = createContext<ChatValue | null>(null);

export function useChat() {
  const value = use(ChatContext);
  if (!value) throw new Error('useChat needs <ChatProvider>');
  return value;
}

/** Lives above the screens, so a reply keeps arriving and bills stay while you look elsewhere. */
export function ChatProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [items, dispatch] = useReducer(chatReducer, []);
  const [busy, setBusy] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [memory, setMemory] = useState(NOTHING);
  const [history, setHistory] = useState<ChatValue['history']>('idle');
  const [historyError, setHistoryError] = useState<unknown>(null);
  const started = useRef(false);
  const running = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    if (started.current) return;
    started.current = true;
    setHistory('loading');
    getHistory().then(
      (saved) => {
        dispatch({ type: 'history', messages: saved.messages, preview: saved.preview });
        setSuggestions(saved.suggestions);
        setMemory(saved.memory);
        setHistory('ready');
      },
      (error: unknown) => {
        started.current = false;
        setHistoryError(error);
        setHistory('failed');
      },
    );
  }, []);

  const send = useCallback(
    (message: string, dishId?: string) => {
      if (running.current) return;
      const controller = new AbortController();
      running.current = controller;
      setBusy(true);
      setSuggestions([]);
      dispatch({ type: 'send', text: message });

      void (async () => {
        let finished = false;
        try {
          for await (const event of streamChat(message, controller.signal, dishId)) {
            if (event.type === 'cart') queryClient.setQueryData(cartKey, event.data);
            // A second ask changes nothing, and may be for a group order.
            if (event.type === 'preview' && !event.data.second_ask) queryClient.setQueryData(cartKey, event.data.cart);
            if (event.type === 'order') {
              storeOrder(queryClient, event.data);
              void queryClient.invalidateQueries({ queryKey: ordersKey });
              void queryClient.invalidateQueries({ queryKey: cartKey });
            }
            if (event.type === 'suggestions') setSuggestions(event.data.chips);
            if (event.type === 'memory') setMemory(event.data);
            // Genie saved an allergy or a diet, so the profile page and every menu must show it.
            if (event.type === 'profile') void queryClient.invalidateQueries();
            if (event.type === 'done') finished = true;
            dispatch({ type: 'event', event });
          }
          if (!finished && !controller.signal.aborted) throw new Error('stream cut short');
        } catch (error) {
          if (controller.signal.aborted) return;
          // The reply may have changed things before it broke, so do not offer to resend blindly.
          void queryClient.invalidateQueries({ queryKey: cartKey });
          dispatch({
            type: 'fail',
            message: `${friendlyError(error)} Check your cart and orders before you ask again.`,
            retry: message,
          });
        } finally {
          if (running.current === controller) {
            running.current = null;
            setBusy(false);
          }
        }
      })();
    },
    [queryClient],
  );

  const reset = useCallback(async () => {
    running.current?.abort();
    running.current = null;
    setBusy(false);
    await resetChat();
    dispatch({ type: 'reset' });
    const fresh = await getHistory();
    setSuggestions(fresh.suggestions);
    setMemory(fresh.memory);
  }, []);

  const value = useMemo(
    () => ({ items, busy, suggestions, memory, history, historyError, load, send, reset }),
    [items, busy, suggestions, memory, history, historyError, load, send, reset],
  );
  return <ChatContext value={value}>{children}</ChatContext>;
}

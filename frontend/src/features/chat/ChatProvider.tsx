import { useQueryClient } from '@tanstack/react-query';
import { createContext, type ReactNode, use, useCallback, useReducer, useRef, useState } from 'react';
import { getHistory, resetChat, streamChat } from '../../api/chat';
import { friendlyError } from '../../lib/messages';
import { cartKey } from '../cart/useCart';
import { type ChatItem, chatReducer } from './chatReducer';

interface ChatValue {
  items: ChatItem[];
  busy: boolean;
  history: 'idle' | 'loading' | 'ready' | 'failed';
  historyError: unknown;
  load: () => void;
  send: (message: string) => void;
  reset: () => Promise<void>;
}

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
  const [history, setHistory] = useState<ChatValue['history']>('idle');
  const [historyError, setHistoryError] = useState<unknown>(null);
  const started = useRef(false);
  const running = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    if (started.current) return;
    started.current = true;
    setHistory('loading');
    getHistory().then(
      ({ messages, preview }) => {
        dispatch({ type: 'history', messages, preview });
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
    (message: string) => {
      if (running.current) return;
      const controller = new AbortController();
      running.current = controller;
      setBusy(true);
      dispatch({ type: 'send', text: message });

      void (async () => {
        let finished = false;
        try {
          for await (const event of streamChat(message, controller.signal)) {
            if (event.type === 'cart') queryClient.setQueryData(cartKey, event.data);
            if (event.type === 'preview') queryClient.setQueryData(cartKey, event.data.cart);
            if (event.type === 'order') {
              queryClient.setQueryData(['order', event.data.order_id], event.data);
              void queryClient.invalidateQueries({ queryKey: ['orders'] });
              void queryClient.invalidateQueries({ queryKey: cartKey });
            }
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
  }, []);

  return (
    <ChatContext value={{ items, busy, history, historyError, load, send, reset }}>{children}</ChatContext>
  );
}

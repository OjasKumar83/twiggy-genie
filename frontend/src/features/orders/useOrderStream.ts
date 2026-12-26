import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { orderEventsUrl } from '../../api/orders';
import type { Order } from '../../api/types';
import { isActive } from './status';
import { storeOrder } from './useOrders';

type StreamState = 'connecting' | 'live' | 'reconnecting' | 'off';

/** Live order updates. The stream is closed as soon as the order reaches a final status. */
export function useOrderStream(orderId: string, active: boolean): StreamState {
  const queryClient = useQueryClient();
  const [state, setState] = useState<StreamState>('connecting');

  useEffect(() => {
    if (!active) return;
    const source = new EventSource(orderEventsUrl(orderId), { withCredentials: true });
    source.onopen = () => setState('live');
    source.onmessage = (event: MessageEvent<string>) => {
      const order = JSON.parse(event.data) as Order;
      // Otherwise the browser would reconnect for ever after the server finishes.
      if (!isActive(order)) source.close();
      storeOrder(queryClient, order);
    };
    // EventSource retries by itself unless the server refused the request.
    source.onerror = () => setState(source.readyState === EventSource.CLOSED ? 'off' : 'reconnecting');
    return () => source.close();
  }, [orderId, active, queryClient]);

  return state;
}

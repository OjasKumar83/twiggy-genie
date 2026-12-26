import { type QueryClient, useQuery } from '@tanstack/react-query';
import { listOrders } from '../../api/orders';
import type { Order } from '../../api/types';
import { isActive } from './status';

export const ordersKey = ['orders'] as const;
export const orderKey = (orderId: string) => ['order', orderId] as const;

const POLL_MS = 15_000;

/** The user's orders. Looks again now and then while one is on its way, unless `poll` is off. */
export const useOrders = (poll = true) =>
  useQuery({
    queryKey: ordersKey,
    queryFn: listOrders,
    staleTime: POLL_MS,
    refetchInterval: (query) => (poll && query.state.data?.some(isActive) ? POLL_MS : false),
  });

/** Puts a fresh copy of one order everywhere it is shown, without asking the server again. */
export function storeOrder(queryClient: QueryClient, order: Order) {
  queryClient.setQueryData(orderKey(order.order_id), order);
  queryClient.setQueryData<Order[]>(ordersKey, (list) =>
    list?.map((old) => (old.order_id === order.order_id ? order : old)),
  );
}

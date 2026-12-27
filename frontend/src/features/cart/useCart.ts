import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getCart, setQuantity } from '../../api/cart';
import type { Cart } from '../../api/types';

export const cartKey = ['cart'] as const;

export const useCart = () => useQuery({ queryKey: cartKey, queryFn: getCart });

export function useSetQuantity() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ dishId, quantity }: { dishId: string; quantity: number }) => setQuantity(dishId, quantity),
    onSuccess: (cart) => queryClient.setQueryData(cartKey, cart),
  });
}

export const itemCount = (cart: Cart | undefined) =>
  cart?.items.reduce((sum, line) => sum + line.quantity, 0) ?? 0;

/** What an order is made of: a cart, or everybody's dishes in a group. */
export interface Basket {
  total: number;
  items: { dish_id: string; quantity: number }[];
}

/** Changes whenever what would be ordered changes, so an old bill is dropped. */
export const cartSignature = (basket: Basket) =>
  `${basket.total}|${basket.items
    .map((line) => `${line.dish_id}x${line.quantity}`)
    .toSorted()
    .join(',')}`;

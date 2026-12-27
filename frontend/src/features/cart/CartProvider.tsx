import { useQueryClient } from '@tanstack/react-query';
import { createContext, type ReactNode, use, useCallback, useMemo, useState } from 'react';
import { addItem } from '../../api/cart';
import { ApiError } from '../../api/http';
import type { Cart } from '../../api/types';
import { Button } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { useToast } from '../../components/Toast';
import { flyToCart } from '../../lib/flight';
import { friendlyError } from '../../lib/messages';
import { room } from '../room/engine';
import { CartPanel } from './CartPanel';
import { cartKey } from './useCart';
import styles from './Cart.module.css';

interface DishRef {
  dish_id: string;
  name: string;
}

interface CartActions {
  openCart: () => void;
  /** `from` is the control that was pressed; the dish's picture flies from there to the cart. */
  addDish: (dish: DishRef, from?: Element) => void;
  addingId: string | null;
}

const CartContext = createContext<CartActions | null>(null);

export function useCartActions() {
  const value = use(CartContext);
  if (!value) throw new Error('useCartActions needs <CartProvider>');
  return value;
}

export function CartProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [addingId, setAddingId] = useState<string | null>(null);
  const [replacing, setReplacing] = useState<DishRef | null>(null);

  const add = useCallback(async (dish: DishRef, replaceCart: boolean, from?: Element) => {
    setAddingId(dish.dish_id);
    // Found before the request, because the pressed button is gone once the dish is in the cart.
    const card = from?.closest('[data-dish]');
    try {
      queryClient.setQueryData(cartKey, await addItem(dish.dish_id, 1, replaceCart));
      if (card) room.drop(card);
      flyToCart(card);
      toast(`Added ${dish.name} to your cart`, 'said');
    } catch (error) {
      // Never empty a cart without asking first.
      if (error instanceof ApiError && error.code === 'DIFFERENT_RESTAURANT') setReplacing(dish);
      else toast(friendlyError(error), 'error');
    } finally {
      setAddingId(null);
    }
  }, [queryClient, toast]);

  const actions = useMemo<CartActions>(
    () => ({ openCart: () => setOpen(true), addDish: (dish, from) => void add(dish, false, from), addingId }),
    [add, addingId],
  );

  const oldPlace = queryClient.getQueryData<Cart>(cartKey)?.restaurant_name ?? 'another restaurant';

  return (
    <CartContext value={actions}>
      {children}
      <Dialog open={open} onClose={() => setOpen(false)} title="Your cart" variant="drawer">
        <CartPanel onLeave={() => setOpen(false)} />
      </Dialog>
      <Dialog open={replacing !== null} onClose={() => setReplacing(null)} title="Start a new cart?">
        <div className={styles.ask}>
          <p>
            Your cart has food from <strong>{oldPlace}</strong>. One order can only come from one restaurant.
          </p>
          <p>
            If you start a new cart, the old items are removed and <strong>{replacing?.name}</strong> is added.
          </p>
          <Button
            wide
            onClick={() => {
              if (replacing) void add(replacing, true);
              setReplacing(null);
            }}
          >
            Start a new cart
          </Button>
          <Button wide variant="secondary" onClick={() => setReplacing(null)}>
            Keep my cart
          </Button>
        </div>
      </Dialog>
    </CartContext>
  );
}

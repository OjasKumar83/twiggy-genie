import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { previewOrder } from '../../api/cart';
import { ApiError } from '../../api/http';
import { placeOrder } from '../../api/orders';
import type { Cart, Preview } from '../../api/types';
import { secondAskReasons } from '../../lib/messages';
import { cartKey, cartSignature } from './useCart';

interface Review {
  preview: Preview;
  confirmationId: string;
  /** Set when the server wants a second yes before it will place the order. */
  secondAsk: string | null;
}

const SECOND_ASK_PAUSE_MS = 1500;

/** Preview, then a separate confirm. Nothing here places an order without a button press for that exact bill. */
export function useCheckout(cart: Cart | undefined, onPlaced: () => void) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [review, setReview] = useState<Review | null>(null);

  const check = useMutation({
    mutationFn: previewOrder,
    onSuccess: (preview) =>
      setReview({ preview, confirmationId: preview.confirmation_id, secondAsk: null }),
  });

  const place = useMutation({
    mutationFn: placeOrder,
    onSuccess: async (result) => {
      if (result.result === 'second_confirmation_required' && result.confirmation_id) {
        const confirmationId = result.confirmation_id;
        setReview((old) => old && { ...old, confirmationId, secondAsk: secondAskReasons(result.message) });
        return;
      }
      if (!result.order) return;
      setReview(null);
      onPlaced();
      queryClient.setQueryData(['order', result.order.order_id], result.order);
      await navigate(`/orders/${result.order.order_id}`, { state: { justPlaced: true } });
      void queryClient.invalidateQueries({ queryKey: cartKey });
      void queryClient.invalidateQueries({ queryKey: ['orders'] });
    },
  });

  const current = review && cart && cartSignature(review.preview.cart) === cartSignature(cart) ? review : null;

  // The second "yes" appears where the first one was, so it waits a moment before it can be pressed.
  const [armed, setArmed] = useState(true);
  const secondAsk = current?.secondAsk;
  useEffect(() => {
    if (!secondAsk) return;
    setArmed(false);
    const timer = window.setTimeout(() => setArmed(true), SECOND_ASK_PAUSE_MS);
    return () => window.clearTimeout(timer);
  }, [secondAsk]);

  return {
    armed,
    unsure: place.error instanceof ApiError && ['NETWORK', 'SERVER'].includes(place.error.code),
    review: current,
    checking: check.isPending,
    placing: place.isPending,
    error: place.error ?? check.error,
    check: () => {
      place.reset();
      check.mutate();
    },
    confirm: () => current && place.mutate(current.confirmationId),
    back: () => {
      place.reset();
      check.reset();
      setReview(null);
    },
  };
}

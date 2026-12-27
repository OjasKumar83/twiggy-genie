import { type QueryKey, useMutation, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';
import { previewOrder } from '../../api/cart';
import { ApiError } from '../../api/http';
import { placeOrder } from '../../api/orders';
import type { Preview } from '../../api/types';
import { friendlyError } from '../../lib/messages';
import { orderPath } from '../../lib/paths';
import { ordersKey, storeOrder } from '../orders/useOrders';
import { type Basket, cartKey, cartSignature } from './useCart';

interface Review {
  preview: Preview;
  confirmationId: string;
  /** Set when the server wants a second yes before it will place the order. */
  secondAsk: string[] | null;
}

/** The old bill can't be used any more, but a new one can be shown straight away. */
const STALE_BILL = new Set(['CART_CHANGED', 'CONFIRMATION_EXPIRED']);

/** Lost, late or broken replies. The order may still have gone through, so nobody is asked to press "yes" again. */
const noClearAnswer = (error: ApiError) => error.status === 0 || error.status >= 500;

const NEW_BILL_PAUSE_MS = 1500;

interface Options {
  /** Asks the server for the bill. */
  preview?: () => Promise<Preview>;
  /** Where the basket is kept, to load it again when its bill is refused. */
  basketKey?: QueryKey;
  onPlaced?: () => void;
}

export type Checkout = ReturnType<typeof useCheckout>;

/**
 * Preview, then a separate confirm, for a cart or a group order. Nothing here places an order without a
 * button press for that exact bill.
 */
export function useCheckout(basket: Basket | undefined, { preview = previewOrder, basketKey = cartKey, onPlaced }: Options = {}) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [review, setReview] = useState<Review | null>(null);
  /** Why this is a new bill, when the previous one was refused. */
  const [renewed, setRenewed] = useState<string | null>(null);
  /** The basket changed while its bill was open. */
  const [outdated, setOutdated] = useState(false);

  const check = useMutation({
    mutationFn: preview,
    onSuccess: (bill) => setReview({ preview: bill, confirmationId: bill.confirmation_id, secondAsk: null }),
  });

  const place = useMutation({
    mutationFn: placeOrder,
    onSuccess: async (result) => {
      if (result.result === 'second_confirmation_required' && result.confirmation_id) {
        const confirmationId = result.confirmation_id;
        setRenewed(null);
        setReview((old) => old && { ...old, confirmationId, secondAsk: result.reasons });
        return;
      }
      if (!result.order) return;
      setReview(null);
      onPlaced?.();
      storeOrder(queryClient, result.order);
      await navigate(orderPath(result.order.order_id), { state: { justPlaced: true } });
      void queryClient.invalidateQueries({ queryKey: basketKey });
      void queryClient.invalidateQueries({ queryKey: ordersKey });
    },
    onError: async (error) => {
      if (!(error instanceof ApiError) || !STALE_BILL.has(error.code)) return;
      setRenewed(friendlyError(error));
      setReview(null);
      place.reset();
      await queryClient.invalidateQueries({ queryKey: basketKey });
      check.mutate(); // only a preview: placing still needs a new press
    },
  });

  const current = review && basket && cartSignature(review.preview.cart) === cartSignature(basket) ? review : null;

  // Once a bill has matched the basket and then stops matching, it is gone for good, even if the same dishes
  // come back. Before the first match, the basket on screen may just be a moment behind the bill.
  const [matched, setMatched] = useState<string | null>(null);
  if (current && matched !== current.confirmationId) setMatched(current.confirmationId);
  if (review && !current && matched === review.confirmationId) {
    setReview(null);
    setOutdated(true);
  }

  // A new "yes" button appears where the old one was, so it waits a moment before it can be pressed.
  const pauseFor = current && (current.secondAsk || renewed) ? current.confirmationId : null;
  /** The bill whose pause is over. */
  const [waitedFor, setWaitedFor] = useState<string | null>(null);
  const armed = pauseFor === null || waitedFor === pauseFor;
  useEffect(() => {
    if (!pauseFor) return;
    const timer = window.setTimeout(() => setWaitedFor(pauseFor), NEW_BILL_PAUSE_MS);
    return () => window.clearTimeout(timer);
  }, [pauseFor]);

  return {
    armed,
    renewed,
    unsure: place.error instanceof ApiError && noClearAnswer(place.error),
    review: current,
    outdated,
    checking: check.isPending,
    placing: place.isPending,
    error: place.error ?? check.error,
    check: () => {
      setRenewed(null);
      setOutdated(false);
      place.reset();
      check.mutate();
    },
    confirm: () => current && place.mutate(current.confirmationId),
    back: () => {
      setRenewed(null);
      place.reset();
      check.reset();
      setReview(null);
    },
  };
}

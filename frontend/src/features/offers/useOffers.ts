import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { applyOffer, getCartOffer, getOffers, removeOffer } from '../../api/offers';
import type { Cart, CartOffer } from '../../api/types';
import { cartKey, cartSignature } from '../cart/useCart';
import { useUser } from '../auth/useSession';

/** The offer each restaurant in the user's city has, by restaurant id. */
export function useOffers() {
  const { city } = useUser();
  const { data } = useQuery({
    queryKey: ['offers', city],
    queryFn: getOffers,
    staleTime: 5 * 60_000,
    select: (offers) => new Map(offers.map((offer) => [offer.restaurant_id, offer])),
  });
  return data;
}

// The cart is part of the key, so any change to it, from a button or from Genie, asks again.
const offerKey = (cart: Cart) => ['cart-offer', cart.restaurant_id, cartSignature(cart)] as const;

export function useCartOffer(cart: Cart) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: offerKey(cart),
    queryFn: getCartOffer,
    enabled: cart.items.length > 0,
    placeholderData: keepPreviousData,
  });

  const change = useMutation({
    mutationFn: (apply: boolean) => (apply ? applyOffer() : removeOffer()),
    onSuccess: (next, apply) => {
      const offer = queryClient.getQueryData<CartOffer | null>(offerKey(cart));
      if (offer) queryClient.setQueryData(offerKey(next), { ...offer, applied: apply });
      queryClient.setQueryData(cartKey, next);
      void queryClient.invalidateQueries({ queryKey: ['cart-offer'] });
    },
  });

  // Never show the last restaurant's offer while the new one is on its way.
  const offer = query.data?.restaurant_id === cart.restaurant_id ? query.data : null;
  return { offer, updating: query.isPlaceholderData, change };
}

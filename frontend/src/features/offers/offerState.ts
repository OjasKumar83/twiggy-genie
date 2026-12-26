import type { CartOffer } from '../../api/types';

/** Which message the cart shows. Every amount comes from the server. */
export function offerState(offer: CartOffer): 'saving' | 'waiting' | 'ready' | 'short' | 'none' {
  if (offer.applied) return offer.saving > 0 ? 'saving' : 'waiting';
  if (offer.add_more > 0) return 'short';
  return offer.saving > 0 ? 'ready' : 'none';
}

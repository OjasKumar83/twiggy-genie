import type { Offer, RestaurantMatch } from '../../api/types';

export interface Filters {
  cuisine: string | null;
  /** Minutes. `null` means any time is fine. */
  within: number | null;
  offersOnly: boolean;
  topRated: boolean;
}

export const NO_FILTERS: Filters = { cuisine: null, within: null, offersOnly: false, topRated: false };

const TOP = 4;

export const soonest = (restaurant: RestaurantMatch) =>
  Math.min(...restaurant.matching_dishes.map((dish) => dish.eta_minutes));

export function applyFilters(
  restaurants: RestaurantMatch[],
  { cuisine, within, offersOnly, topRated }: Filters,
  offers: Map<string, Offer> | undefined,
): RestaurantMatch[] {
  return restaurants.filter(
    (restaurant) =>
      (!cuisine || restaurant.cuisine === cuisine) &&
      // A closed kitchen brings nothing within any time.
      (within === null || (restaurant.is_open && soonest(restaurant) <= within)) &&
      (!offersOnly || (restaurant.is_open && Boolean(offers?.has(restaurant.restaurant_id)))) &&
      (!topRated || restaurant.rating >= TOP),
  );
}

/** The quickest and slowest arrival among open kitchens, rounded out to fives, for the ends of the dial. */
export function timeRange(restaurants: RestaurantMatch[]): [number, number] | null {
  const times = restaurants.filter((restaurant) => restaurant.is_open).map(soonest);
  if (times.length < 2) return null;
  const low = Math.ceil(Math.min(...times) / 5) * 5;
  const high = Math.ceil(Math.max(...times) / 5) * 5;
  return low < high ? [low, high] : null;
}

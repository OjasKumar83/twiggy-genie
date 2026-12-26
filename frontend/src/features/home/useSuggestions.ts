import { useQuery } from '@tanstack/react-query';
import { searchRestaurants } from '../../api/restaurants';
import type { Dish, RestaurantMatch, SearchResult } from '../../api/types';
import { baseDishName } from '../../lib/dishImage';

export interface DishPick {
  name: string;
  dish: Dish;
  restaurant: RestaurantMatch;
}

const BATCH = 4;

/**
 * One open restaurant for each suggested dish, in order, until `count` are found. Asks a few dishes at a
 * time, so a long list does not turn into a burst of searches. The server has already removed dishes
 * unsafe for this user.
 */
export function useSuggestions(names: string[], city: string, count: number, enabled = true) {
  return useQuery({
    queryKey: ['search', city, 'suggestions', names, count],
    enabled,
    staleTime: 5 * 60_000,
    queryFn: async ({ signal }) => {
      const picks: DishPick[] = [];
      for (let start = 0; start < names.length && picks.length < count; start += BATCH) {
        const batch = names.slice(start, start + BATCH);
        const results = await Promise.all(
          batch.map((query) => searchRestaurants({ query, limit: 12 }, signal)),
        );
        picks.push(...pickDishes(batch, results, picks));
      }
      return picks.slice(0, count);
    },
  });
}

function pickDishes(names: string[], results: SearchResult[], before: DishPick[]): DishPick[] {
  const used = new Set(before.map((pick) => pick.restaurant.restaurant_id));
  return names.flatMap((name, index) => {
    // The server offers close matches when nothing is exact, so check the name here.
    const offers = (results[index]?.restaurants ?? []).flatMap((restaurant) => {
      const [dish] = restaurant.matching_dishes
        .filter((candidate) => baseDishName(candidate.name) === name)
        .sort((a, b) => a.price - b.price);
      return dish ? [{ name, dish, restaurant }] : [];
    });
    const pick = offers.find((offer) => !used.has(offer.restaurant.restaurant_id)) ?? offers[0];
    if (!pick) return [];
    used.add(pick.restaurant.restaurant_id);
    return [pick];
  });
}

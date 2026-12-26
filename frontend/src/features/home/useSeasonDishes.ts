import { useQueries, type UseQueryResult } from '@tanstack/react-query';
import { searchRestaurants } from '../../api/restaurants';
import type { Dish, RestaurantMatch, SearchResult } from '../../api/types';
import { baseDishName } from '../../lib/dishImage';

export interface SeasonPick {
  name: string;
  dish: Dish;
  restaurant: RestaurantMatch;
}

const SHOWN = 6;

/** One open restaurant for each seasonal dish. The server has already removed dishes unsafe for this user. */
export function useSeasonDishes(dishes: string[], city: string) {
  return useQueries({
    queries: dishes.map((name) => ({
      queryKey: ['search', city, name],
      queryFn: ({ signal }: { signal: AbortSignal }) => searchRestaurants({ query: name, limit: 12 }, signal),
      staleTime: 5 * 60_000,
    })),
    combine: (results: UseQueryResult<SearchResult>[]) => ({
      picks: pickDishes(dishes, results.map((result) => result.data)),
      pending: results.some((result) => result.isPending),
      error: results.find((result) => result.isError)?.error ?? null,
      retry: () => results.forEach((result) => void (result.isError && result.refetch())),
    }),
  });
}

function pickDishes(names: string[], results: (SearchResult | undefined)[]): SeasonPick[] {
  const used = new Set<string>();
  const picks: SeasonPick[] = [];
  names.forEach((name, index) => {
    // The server offers close matches when nothing is exact, so check the name here.
    const offers = (results[index]?.restaurants ?? []).flatMap((restaurant) => {
      const [dish] = restaurant.matching_dishes
        .filter((candidate) => baseDishName(candidate.name) === name)
        .sort((a, b) => a.price - b.price);
      return dish ? [{ name, dish, restaurant }] : [];
    });
    const pick = offers.find((offer) => !used.has(offer.restaurant.restaurant_id)) ?? offers[0];
    if (pick) {
      used.add(pick.restaurant.restaurant_id);
      picks.push(pick);
    }
  });
  return picks.slice(0, SHOWN);
}

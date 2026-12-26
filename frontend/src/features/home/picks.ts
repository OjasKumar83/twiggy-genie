import type { Dish, RestaurantMatch } from '../../api/types';
import { baseDishName } from '../../lib/dishImage';

interface DishPick {
  name: string;
  dish: Dish;
  restaurant: RestaurantMatch;
}

/** What open kitchens sell, by dish name, cheapest version first. */
function menuByName(restaurants: RestaurantMatch[]) {
  const menu = new Map<string, DishPick[]>();
  for (const restaurant of restaurants) {
    if (!restaurant.is_open) continue;
    for (const dish of restaurant.matching_dishes) {
      const name = baseDishName(dish.name);
      const sold = menu.get(name) ?? [];
      sold.push({ name, dish, restaurant });
      menu.set(name, sold);
    }
  }
  for (const sold of menu.values()) sold.sort((a, b) => a.dish.price - b.dish.price);
  return menu;
}

/** One offer for each dish name, in the order given, from a different kitchen each time where possible. */
export function pickDishes(names: string[], restaurants: RestaurantMatch[], count: number): DishPick[] {
  const menu = menuByName(restaurants);
  const used = new Set<string>();
  const picks: DishPick[] = [];
  for (const name of new Set(names)) {
    if (picks.length === count) break;
    const sold = menu.get(name);
    const pick = sold?.find(({ restaurant }) => !used.has(restaurant.restaurant_id)) ?? sold?.[0];
    if (!pick) continue;
    used.add(pick.restaurant.restaurant_id);
    picks.push(pick);
  }
  return picks;
}

/** Dish names on sale now, best rated first. */
export const popularNames = (restaurants: RestaurantMatch[]) => [
  ...new Set(
    restaurants
      .filter((restaurant) => restaurant.is_open)
      .flatMap((restaurant) => restaurant.matching_dishes)
      .toSorted((a, b) => b.rating - a.rating)
      .map((dish) => baseDishName(dish.name)),
  ),
];

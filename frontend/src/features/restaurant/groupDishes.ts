import type { Dish } from '../../api/types';
import { baseDishName } from '../../lib/dishImage';
import { mealAt } from '../../lib/meals';

export interface DishGroup {
  name: string;
  options: Dish[];
  rating: number;
}

/** A menu lists sizes and combos as separate dishes; show them as choices of one dish, best rated first. */
export function groupDishes(dishes: Dish[]): DishGroup[] {
  const byName = new Map<string, Dish[]>();
  for (const dish of dishes) {
    const name = baseDishName(dish.name);
    byName.set(name, [...(byName.get(name) ?? []), dish]);
  }
  return Array.from(byName, ([name, options]) => ({
    name,
    options: options.sort((a, b) => a.price - b.price || a.name.localeCompare(b.name)),
    rating: Math.max(...options.map((dish) => dish.rating)),
  })).sort((a, b) => b.rating - a.rating || a.name.localeCompare(b.name));
}

/** Dishes that were searched for come first, or else two that suit the hour. */
export function arrangeMenu(dishes: Dish[], searched: string[] = []) {
  const meal = mealAt();
  const wanted = searched.length ? searched : meal.dishes;
  const groups = groupDishes(dishes);
  const picked = groups.filter((group) => wanted.includes(group.name)).slice(0, searched.length ? undefined : 2);
  return {
    title: searched.length ? 'You were looking for' : meal.title,
    picked,
    rest: groups.filter((group) => !picked.includes(group)),
  };
}

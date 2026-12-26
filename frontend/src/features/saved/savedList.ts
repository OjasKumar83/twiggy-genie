import type { SavedDish } from '../../api/types';

/** The list after one heart is pressed. Newest first, and pressing twice changes nothing more. */
export function withSaved(list: SavedDish[], item: SavedDish, saved: boolean): SavedDish[] {
  const others = list.filter((dish) => dish.dish_id !== item.dish_id);
  return saved ? [item, ...others] : others;
}

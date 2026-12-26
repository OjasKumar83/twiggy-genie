import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { baseDishName } from './dishImage';
import { CITIES } from './labels';
import { mealAt, MEALS } from './meals';

/** A moment given as India time. */
const ist = (time: string) => new Date(`2026-12-26T${time}:00+05:30`);

describe('mealAt', () => {
  it('follows India time, whatever the visitor’s clock says', () => {
    const cases: [string, string][] = [
      ['00:00', 'late'],
      ['04:59', 'late'],
      ['05:00', 'breakfast'],
      ['10:59', 'breakfast'],
      ['11:00', 'lunch'],
      ['15:59', 'lunch'],
      ['16:00', 'snacks'],
      ['19:00', 'dinner'],
      ['22:59', 'dinner'],
      ['23:00', 'late'],
    ];
    for (const [time, meal] of cases) expect(mealAt(ist(time)).id, time).toBe(meal);
  });
});

const data = (file: string) => new URL(`../../../backend/data/${file}`, import.meta.url);

describe.skipIf(!existsSync(data('dishes.json')))('meal dishes', () => {
  const load = <T>(file: string) => JSON.parse(readFileSync(data(file), 'utf8')) as T;
  const dishes = load<{ restaurant_id: string; name: string; veg_type: string }[]>('dishes.json');

  it('are all names that exist on a menu', () => {
    const names = new Set(dishes.map((dish) => baseDishName(dish.name)));
    expect(MEALS.flatMap((meal) => meal.dishes).filter((dish) => !names.has(dish))).toEqual([]);
  });

  it.each(CITIES)('give a vegetarian at least four dishes at any hour in %s', (city) => {
    const open = new Set(
      load<{ id: string; city: string; is_open: boolean }[]>('restaurants.json')
        .filter((restaurant) => restaurant.city === city && restaurant.is_open)
        .map((restaurant) => restaurant.id),
    );
    const sold = new Set(dishes.filter((dish) => dish.veg_type === 'veg' && open.has(dish.restaurant_id)).map((dish) => baseDishName(dish.name)));
    for (const meal of MEALS) {
      expect(meal.dishes.filter((name) => sold.has(name)).length, meal.id).toBeGreaterThanOrEqual(4);
    }
  });
});

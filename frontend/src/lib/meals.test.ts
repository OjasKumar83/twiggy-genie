import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { baseDishName } from './dishImage';
import { mealAt, mealDishes, MEALS } from './meals';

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

  it('puts dishes that also suit the season first', () => {
    const dinner = MEALS.find((meal) => meal.id === 'dinner')!;
    expect(mealDishes(dinner, ['Mutton Biryani'])[0]).toBe('Mutton Biryani');
    expect(mealDishes(dinner, ['Mutton Biryani'])).toHaveLength(dinner.dishes.length);
  });
});

const dataset = new URL('../../../backend/data/dishes.json', import.meta.url);

describe.skipIf(!existsSync(dataset))('meal dishes', () => {
  it('are all names that exist on a menu', () => {
    const names = new Set(
      [...readFileSync(dataset, 'utf8').matchAll(/"name":\s*"([^"]+)"/g)].map((match) => baseDishName(match[1]!)),
    );
    expect(MEALS.flatMap((meal) => meal.dishes).filter((dish) => !names.has(dish))).toEqual([]);
  });
});

import { describe, expect, it } from 'vitest';
import type { Dish, RestaurantMatch } from '../../api/types';
import { pickDishes, popularNames } from './picks';

const kitchen = (id: string, dishes: [name: string, price: number, rating: number][], is_open = true) =>
  ({
    restaurant_id: id,
    is_open,
    matching_dishes: dishes.map(([name, price, rating]) => ({ dish_id: `${id}-${name}`, name, price, rating }) as Dish),
  }) as RestaurantMatch;

const CITY = [
  kitchen('A', [['Masala Dosa (Large)', 200, 4], ['Masala Dosa', 120, 3], ['Idli Sambar', 90, 4.5]]),
  kitchen('B', [['Idli Sambar (Combo)', 150, 4.9]]),
  kitchen('C', [['Rasmalai', 80, 5]], false),
];

describe('pickDishes', () => {
  it('keeps the order asked for and takes the cheapest version', () => {
    const picks = pickDishes(['Idli Sambar', 'Masala Dosa'], CITY, 8);
    expect(picks.map((pick) => pick.name)).toEqual(['Idli Sambar', 'Masala Dosa']);
    expect(picks[1]!.dish.price).toBe(120);
  });

  it('uses another kitchen when one is already in the row', () => {
    const picks = pickDishes(['Masala Dosa', 'Idli Sambar'], CITY, 8);
    expect(picks.map((pick) => pick.restaurant.restaurant_id)).toEqual(['A', 'B']);
  });

  it('leaves out closed kitchens and dishes nobody sells, and stops at the count', () => {
    expect(pickDishes(['Rasmalai', 'Pizza', 'Masala Dosa', 'Idli Sambar'], CITY, 1).map((pick) => pick.name)).toEqual(['Masala Dosa']);
  });
});

it('popularNames lists each open dish once, best rated first', () => {
  expect(popularNames(CITY)).toEqual(['Idli Sambar', 'Masala Dosa']);
});

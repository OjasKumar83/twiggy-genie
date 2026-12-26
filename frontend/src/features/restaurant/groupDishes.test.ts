import { describe, expect, it } from 'vitest';
import type { Dish } from '../../api/types';
import { groupDishes } from './groupDishes';

const dish = (name: string, price: number, rating: number): Dish => ({
  dish_id: `${name}-${price}`,
  name,
  price,
  rating,
  veg_type: 'veg',
  jain_friendly: false,
  spice_level: 1,
  allergens: [],
  prep_minutes: 10,
  eta_minutes: 20,
});

describe('groupDishes', () => {
  it('puts variants together, cheapest first, best rated dish first', () => {
    const groups = groupDishes([
      dish('Idli Sambar', 90, 4.0),
      dish('Masala Dosa (Large)', 150, 4.1),
      dish('Masala Dosa (Regular)', 100, 4.6),
    ]);
    expect(groups.map((group) => group.name)).toEqual(['Masala Dosa', 'Idli Sambar']);
    expect(groups[0]?.options.map((option) => option.price)).toEqual([100, 150]);
  });
});

import { describe, expect, it } from 'vitest';
import type { Offer, RestaurantMatch } from '../../api/types';
import { applyFilters, NO_FILTERS, timeRange } from './filters';

const place = (id: string, cuisine: string, rating: number, minutes: number[], is_open = true) =>
  ({
    restaurant_id: id,
    cuisine,
    rating,
    is_open,
    matching_dishes: minutes.map((eta_minutes) => ({ eta_minutes })),
  }) as RestaurantMatch;

const places = [
  place('quick', 'Biryani', 3.5, [40, 18]),
  place('good', 'Chinese', 4.6, [47]),
  place('closed', 'Biryani', 4.9, [11], false),
];
const offers = new Map([['good', {} as Offer], ['closed', {} as Offer]]);
const ids = (filters: Partial<typeof NO_FILTERS>) =>
  applyFilters(places, { ...NO_FILTERS, ...filters }, offers).map((one) => one.restaurant_id);

describe('restaurant filters', () => {
  it('shows everything at first, closed kitchens too', () => {
    expect(ids({})).toEqual(['quick', 'good', 'closed']);
  });

  it('goes by the quickest dish, and never promises time from a closed kitchen', () => {
    expect(ids({ within: 20 })).toEqual(['quick']);
    expect(ids({ within: 60 })).toEqual(['quick', 'good']);
  });

  it('combines choices', () => {
    expect(ids({ cuisine: 'Biryani' })).toEqual(['quick', 'closed']);
    expect(ids({ offersOnly: true })).toEqual(['good']);
    expect(ids({ topRated: true, cuisine: 'Biryani' })).toEqual(['closed']);
  });
});

describe('the time dial', () => {
  it('runs from the quickest open kitchen to the slowest, in fives', () => {
    expect(timeRange(places)).toEqual([20, 50]);
  });

  it('is left out when there is nothing to choose between', () => {
    expect(timeRange(places.slice(0, 1))).toBeNull();
    expect(timeRange([])).toBeNull();
  });
});

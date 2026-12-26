import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { contrast } from '../lib/contrast';
import { baseDishName } from '../lib/dishImage';
import { CITIES } from '../lib/labels';
import { monthDayInIndia } from './date';
import { containsDay, SEASONS, seasonForDay } from './index';
import type { SeasonColors } from './types';

/** Every "MM-DD" of a leap year, so 29 February is included. */
const everyDay = Array.from({ length: 366 }, (_, i) =>
  new Date(Date.UTC(2028, 0, 1 + i)).toISOString().slice(5, 10),
);

describe('season calendar', () => {
  it('covers 366 distinct days including 29 February', () => {
    expect(new Set(everyDay).size).toBe(366);
    expect(everyDay).toContain('02-29');
  });

  it('maps every day of the year to exactly one season', () => {
    for (const day of everyDay) {
      const matches = SEASONS.filter((season) => containsDay(season, day)).map((s) => s.id);
      expect(matches, day).toHaveLength(1);
    }
  });

  it.each([
    ['12-19', 'chill'],
    ['12-20', 'holiday'],
    ['12-30', 'holiday'],
    ['12-31', 'new-year'],
    ['01-02', 'new-year'],
    ['01-03', 'winter'],
    ['02-29', 'winter'],
    ['03-01', 'spring'],
    ['04-14', 'spring'],
    ['04-15', 'summer'],
    ['06-30', 'summer'],
    ['07-01', 'rainy'],
    ['08-31', 'rainy'],
    ['09-01', 'autumn'],
    ['10-31', 'autumn'],
    ['11-01', 'chill'],
  ])('puts %s in %s', (day, id) => {
    expect(seasonForDay(day).id).toBe(id);
  });

  it('reads the date in India, not in UTC', () => {
    expect(monthDayInIndia(new Date('2026-12-30T18:29:00Z'))).toBe('12-30');
    expect(monthDayInIndia(new Date('2026-12-30T18:31:00Z'))).toBe('12-31');
  });
});

describe.each(SEASONS)('$id colours meet WCAG AA', ({ colors }) => {
  const text: [keyof SeasonColors, keyof SeasonColors][] = [
    ['ink', 'bg'],
    ['ink', 'surface'],
    ['ink', 'surfaceAlt'],
    ['inkSoft', 'bg'],
    ['inkSoft', 'surface'],
    ['inkSoft', 'surfaceAlt'],
    ['accentStrong', 'bg'],
    ['accentStrong', 'surface'],
    ['accentStrong', 'surfaceAlt'],
    ['onAccent', 'accent'],
    ['onAccentSoft', 'accentSoft'],
    ['ink', 'accentSoft'],
    ['heroInk', 'heroBg'],
    ['heroInkSoft', 'heroBg'],
    ['onHeroButton', 'heroButton'],
  ];

  it.each(text)('%s on %s reads at 4.5:1 or better', (front, back) => {
    expect(contrast(colors[front], colors[back])).toBeGreaterThanOrEqual(4.5);
  });

  // Input borders and the focus ring are not text, so they need 3:1.
  it.each<[keyof SeasonColors, keyof SeasonColors]>([
    ['lineStrong', 'surface'],
    ['lineStrong', 'bg'],
    ['accent', 'bg'],
    ['accent', 'surface'],
    ['heroInk', 'heroBg'],
    ['heroButton', 'heroBg'],
  ])('%s stands out from %s at 3:1 or better', (front, back) => {
    expect(contrast(colors[front], colors[back])).toBeGreaterThanOrEqual(3);
  });
});

const data = (file: string) => fileURLToPath(new URL(`../../../backend/data/${file}`, import.meta.url));

// Menus differ a lot by city, so each season lists more dishes than the home screen shows.
describe.skipIf(!existsSync(data('dishes.json')))('season dishes against the dataset', () => {
  const load = <T>(file: string) => JSON.parse(readFileSync(data(file), 'utf8')) as T;

  it.each(CITIES)('%s can fill at least four cards in every season', (city) => {
    const open = new Set(
      load<{ id: string; city: string; is_open: boolean }[]>('restaurants.json')
        .filter((r) => r.city === city && r.is_open)
        .map((r) => r.id),
    );
    const sold = new Set(
      load<{ restaurant_id: string; name: string }[]>('dishes.json')
        .filter((dish) => open.has(dish.restaurant_id))
        .map((dish) => baseDishName(dish.name)),
    );
    for (const season of SEASONS) {
      const available = season.dishes.filter((name) => sold.has(name));
      expect(available.length, `${season.id} in ${city}`).toBeGreaterThanOrEqual(4);
    }
  });
});

import { describe, expect, it } from 'vitest';
import { baseDishName, dishImage, variantLabel } from './dishImage';

describe('dishImage', () => {
  it.each([
    ['Masala Dosa', '/food/masala-dosa.webp'],
    ['Aloo Paratha (Large)', '/food/aloo-paratha.webp'],
    ['Crab Masala (Coastal) (Combo)', '/food/crab-masala.webp'],
  ])('%s -> %s', (name, path) => {
    expect(dishImage(name)).toBe(path);
  });

  it('separates the dish from its variant', () => {
    expect(baseDishName('Crab Masala (Coastal) (Combo)')).toBe('Crab Masala');
    expect(variantLabel('Crab Masala (Coastal) (Combo)')).toBe('Coastal, Combo');
    expect(variantLabel('Crab Masala')).toBe('Classic');
  });
});

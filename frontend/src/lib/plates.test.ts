import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { contrast } from '../test/contrast';
import { dishSlug } from './dishImage';
import { DEFAULT_TONE, hasPlate, PLATES, platesFirst, toneFor } from './plates';

describe.each(Object.entries(PLATES))('%s plate', (name, { bg, ink }) => {
  it('has a cut-out picture', () => {
    expect(existsSync(fileURLToPath(new URL(`../../public/plates/${dishSlug(name)}.webp`, import.meta.url)))).toBe(true);
  });

  it('has a stage colour its text can be read on', () => {
    expect(contrast(bg, ink)).toBeGreaterThanOrEqual(4.5);
  });
});

describe('plates', () => {
  it('ignores the size or style in brackets', () => {
    expect(hasPlate('Masala Dosa (Combo)')).toBe(true);
    expect(toneFor('Masala Dosa (Combo)')).toBe(DEFAULT_TONE);
  });

  it('gives a dish without a plate the same colour every time', () => {
    expect(hasPlate('Vada Pav')).toBe(false);
    expect(toneFor('Vada Pav')).toBe(toneFor('Vada Pav (Special)'));
  });

  it('puts the dishes asked for first, once each, and leaves out those without a plate', () => {
    const names = platesFirst(['Vada Pav', 'Rasmalai', 'Pav Bhaji', 'Rasmalai']);
    expect(names.slice(0, 2)).toEqual(['Rasmalai', 'Pav Bhaji']);
    expect(names).toHaveLength(Object.keys(PLATES).length);
  });
});

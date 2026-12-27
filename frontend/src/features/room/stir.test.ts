import { describe, expect, it } from 'vitest';
import { createStir } from './stir';
import { GRID } from './swirl';

const at = (picture: Uint8Array, column: number, row: number) => {
  const i = (row * GRID.across + column) * 4;
  return [picture[i]!, picture[i + 1]!];
};
const middle = [GRID.across / 2, Math.floor(GRID.down / 2)] as const;

describe('stirring', () => {
  it('moves what is near the hand, and leaves the far side alone', () => {
    const stir = createStir();
    stir.drag(0.5, 0.5, 0.2, 0);
    const picture = stir.picture();
    expect(at(picture, ...middle)[0]).toBeGreaterThan(150);
    expect(at(picture, 0, 0)).toEqual([128, 128]);
  });

  it('pushes outwards from a dish that drops in', () => {
    const stir = createStir();
    stir.drop(0.5, 0.5);
    const picture = stir.picture();
    expect(at(picture, middle[0] - 5, middle[1])[0]).toBeLessThan(128);
    expect(at(picture, middle[0] + 5, middle[1])[0]).toBeGreaterThan(128);
  });

  it('never goes past its limit, and flows back until it is still', () => {
    const stir = createStir();
    for (let i = 0; i < 50; i++) stir.drag(0.5, 0.5, 1, 1);
    expect(at(stir.picture(), ...middle)).toEqual([255, 255]);
    expect(stir.settle(0.1)).toBe(true);
    expect(stir.settle(60)).toBe(false);
  });
});

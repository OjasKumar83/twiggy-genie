import { describe, expect, it } from 'vitest';
import { glowOf } from './photoColor';

const pixels = (...colors: [number, number, number][]) => colors.flatMap((color) => [...color, 255]);

describe('glowOf', () => {
  it('follows the food, not the white plate or the dark table', () => {
    const [red, green, blue] = glowOf(pixels([255, 255, 255], [255, 255, 255], [8, 8, 8], [220, 90, 20]))
      .match(/\d+/g)!
      .map(Number) as [number, number, number];
    expect(red).toBe(255);
    expect(green).toBeLessThan(130);
    expect(blue).toBeLessThan(40);
  });

  it('is bright even when the food is dark', () => {
    expect(glowOf(pixels([80, 40, 20]))).toBe('rgb(255 128 64)');
    expect(glowOf(pixels([100, 100, 100]))).toBe('rgb(255 255 255)');
  });
});

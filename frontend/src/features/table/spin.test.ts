import { describe, expect, it } from 'vitest';
import { geometryFor, placePlate, placesFromFront, plateAt } from './spin';

describe('the turning table', () => {
  it('goes round for ever in both directions', () => {
    expect(plateAt(0, 8)).toBe(0);
    expect(plateAt(8, 8)).toBe(0);
    expect(plateAt(-1, 8)).toBe(7);
    expect(plateAt(-17.4, 8)).toBe(7);
  });

  it('takes the short way round', () => {
    expect(placesFromFront(7, 0, 8)).toBe(-1);
    expect(placesFromFront(1, 0, 8)).toBe(1);
    expect(placesFromFront(0, 7, 8)).toBe(1);
    expect(placesFromFront(0, 0, 1)).toBe(0);
  });

  it.each([
    ['phone', 390, 760],
    ['laptop', 1440, 820],
  ])('shows the front plate whole on a %s', (_, width, height) => {
    const g = geometryFor(width, height);
    const front = placePlate(0, 8, g);
    expect(front).toMatchObject({ scale: 1, opacity: 1 });
    expect(Math.abs(front.turn)).toBe(0);
    expect(front.x + g.size / 2).toBeLessThanOrEqual(width);
    expect(front.y - g.size / 2).toBeGreaterThanOrEqual(0);
    expect(front.y + g.size / 2).toBeLessThanOrEqual(height);
  });

  it('makes neighbours smaller, and hides a plate as it changes ends', () => {
    const g = geometryFor(1440, 820);
    expect(placePlate(1, 8, g).scale).toBeLessThan(0.7);
    expect(placePlate(4, 8, g).opacity).toBe(0);
  });
});

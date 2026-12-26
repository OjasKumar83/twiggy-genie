import { describe, expect, it } from 'vitest';
import { ENDPOINTS } from '../api/endpoints';
import { joinApiRoot } from './config';
import { orderPath, restaurantPath, searchPath } from './paths';

describe('addresses', () => {
  it.each([
    ['http://localhost:8000', '/api', 'http://localhost:8000/api'],
    ['https://api.example.com/', 'v2/', 'https://api.example.com/v2'],
    ['https://api.example.com', '', 'https://api.example.com'],
    ['', '/api', '/api'],
  ])('joins %s and %s', (base, prefix, root) => {
    expect(joinApiRoot(base, prefix)).toBe(root);
  });

  it('fills in and escapes page addresses', () => {
    expect(orderPath('a/b')).toBe('/orders/a%2Fb');
    expect(restaurantPath('R1')).toBe('/restaurants/R1');
    const link = restaurantPath('R1', ['Dal & Rice', 'Idli']);
    expect(new URL(link, 'http://x').searchParams.getAll('dish')).toEqual(['Dal & Rice', 'Idli']);
    expect(new URL(searchPath('a&b c'), 'http://x').searchParams.get('q')).toBe('a&b c');
  });

  it('escapes ids in backend routes', () => {
    expect(ENDPOINTS.cancelOrder('a/b')).toBe('/orders/a%2Fb/cancel');
  });
});

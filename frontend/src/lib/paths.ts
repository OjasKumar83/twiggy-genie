/** Every page address. The router and all links use these, so a page moves by changing one line. */

import { generatePath } from 'react-router';

export const PATHS = {
  home: '/',
  welcome: '/welcome',
  login: '/login',
  signup: '/signup',
  search: '/search',
  restaurant: '/restaurants/:restaurantId',
  genie: '/genie',
  orders: '/orders',
  order: '/orders/:orderId',
  profile: '/profile',
  credits: '/credits',
} as const;

export const orderPath = (orderId: string) => generatePath(PATHS.order, { orderId });

export const searchPath = (query: string) => `${PATHS.search}?${new URLSearchParams({ q: query })}`;

/** Dish names are shown first on the menu. */
export function restaurantPath(restaurantId: string, dishes: string[] = []): string {
  const path = generatePath(PATHS.restaurant, { restaurantId });
  return dishes.length ? `${path}?${new URLSearchParams(dishes.map((name) => ['dish', name]))}` : path;
}

/** Every page address. The router and all links use these, so a page moves by changing one line. */

import { generatePath, matchPath } from 'react-router';
import { APP_PATH } from './config';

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
  group: '/group/:groupId', // the backend puts this address in the links it hands out
  profile: '/profile',
  credits: '/credits',
} as const;

export const orderPath = (orderId: string) => generatePath(PATHS.order, { orderId });

export const groupPath = (groupId: string) => generatePath(PATHS.group, { groupId });

export const searchPath = (query: string) => `${PATHS.search}?${new URLSearchParams({ q: query })}`;

/** Dish names are shown first on the menu. */
export function restaurantPath(restaurantId: string, dishes: string[] = []): string {
  const path = generatePath(PATHS.restaurant, { restaurantId });
  return dishes.length ? `${path}?${new URLSearchParams(dishes.map((name) => ['dish', name]))}` : path;
}

/** The page of a group order link to this website, or null for any other address. */
export function groupPathIn(address: string, origin = window.location.origin): string | null {
  if (!URL.canParse(address)) return null;
  const url = new URL(address);
  if (url.origin !== origin || !url.pathname.startsWith(APP_PATH)) return null;
  const path = `/${url.pathname.slice(APP_PATH.length)}`;
  return matchPath(PATHS.group, path) && path;
}

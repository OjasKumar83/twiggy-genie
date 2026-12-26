import { createLimiter } from '../lib/limit';
import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { MenuResult, SearchResult } from './types';

export interface SearchParams {
  query?: string;
  limit?: number;
  include_closed?: boolean;
}

/** However many screens ask at once, the server sees four searches at a time. */
const limited = createLimiter(4);

export function searchRestaurants(params: SearchParams, signal?: AbortSignal) {
  const search = new URLSearchParams();
  if (params.query) search.set('query', params.query);
  if (params.limit) search.set('limit', String(params.limit));
  if (params.include_closed) search.set('include_closed', 'true');
  return limited(() => {
    signal?.throwIfAborted();
    return request<SearchResult>(`${ENDPOINTS.restaurants}?${search}`, { signal });
  });
}

export const getMenu = (restaurantId: string) =>
  request<MenuResult>(ENDPOINTS.menu(restaurantId));

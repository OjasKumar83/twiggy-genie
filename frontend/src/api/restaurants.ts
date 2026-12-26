import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { MenuResult, SearchResult } from './types';

interface SearchParams {
  query?: string;
  limit?: number;
  include_closed?: boolean;
}

export function searchRestaurants(params: SearchParams, signal?: AbortSignal) {
  const search = new URLSearchParams();
  if (params.query) search.set('query', params.query);
  if (params.limit) search.set('limit', String(params.limit));
  if (params.include_closed) search.set('include_closed', 'true');
  return request<SearchResult>(`${ENDPOINTS.restaurants}?${search}`, { signal });
}

export const getMenu = (restaurantId: string) =>
  request<MenuResult>(ENDPOINTS.menu(restaurantId));

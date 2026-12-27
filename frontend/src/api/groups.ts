import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { Group, Preview } from './types';

/** Without a restaurant, the one in the cart is used. A cart from the same restaurant moves into the group. */
export const startGroup = (restaurantId?: string) =>
  request<Group>(ENDPOINTS.groups, { method: 'POST', body: { restaurant_id: restaurantId ?? null } });

/** Open groups the user hosts or has added a dish to. */
export const listGroups = () => request<Group[]>(ENDPOINTS.groups);

export const getGroup = (groupId: string, signal?: AbortSignal) => request<Group>(ENDPOINTS.group(groupId), { signal });

/** How many of a dish this user wants. 0 removes it. */
export const setGroupQuantity = (groupId: string, dishId: string, quantity: number) =>
  request<Group>(ENDPOINTS.groupDish(groupId, dishId), { method: 'PUT', body: { quantity } });

// The rest is for the host only.

export const removeGroupLine = (groupId: string, lineId: number) =>
  request<Group>(ENDPOINTS.groupLine(groupId, lineId), { method: 'DELETE' });

export const setGroupOffer = (groupId: string, apply: boolean) =>
  request<Group>(ENDPOINTS.groupOffer(groupId), { method: apply ? 'POST' : 'DELETE' });

export const previewGroup = (groupId: string) =>
  request<Preview>(ENDPOINTS.groupPreview(groupId), { method: 'POST' });

export const closeGroup = (groupId: string) => request<void>(ENDPOINTS.group(groupId), { method: 'DELETE' });

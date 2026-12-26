import { request } from './http';
import type { Cart, Preview } from './types';

export const getCart = () => request<Cart>('/api/cart');

export const addItem = (dishId: string, quantity = 1, replaceCart = false) =>
  request<Cart>('/api/cart/items', {
    method: 'POST',
    body: { dish_id: dishId, quantity, replace_cart: replaceCart },
  });

export const setQuantity = (dishId: string, quantity: number) =>
  request<Cart>(`/api/cart/items/${encodeURIComponent(dishId)}`, {
    method: 'PATCH',
    body: { quantity },
  });

export const previewOrder = () => request<Preview>('/api/cart/preview', { method: 'POST' });

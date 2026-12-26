import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { Cart, Preview } from './types';

export const getCart = () => request<Cart>(ENDPOINTS.cart);

export const addItem = (dishId: string, quantity = 1, replaceCart = false) =>
  request<Cart>(ENDPOINTS.cartItems, {
    method: 'POST',
    body: { dish_id: dishId, quantity, replace_cart: replaceCart },
  });

export const setQuantity = (dishId: string, quantity: number) =>
  request<Cart>(ENDPOINTS.cartItem(dishId), {
    method: 'PATCH',
    body: { quantity },
  });

export const previewOrder = () => request<Preview>(ENDPOINTS.cartPreview, { method: 'POST' });

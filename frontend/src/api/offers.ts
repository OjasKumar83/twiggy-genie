import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { Cart, CartOffer, Offer } from './types';

export const getOffers = () => request<Offer[]>(ENDPOINTS.offers);
export const getCartOffer = () => request<CartOffer | null>(ENDPOINTS.cartOffer);
export const applyOffer = () => request<Cart>(ENDPOINTS.cartOffer, { method: 'POST' });
export const removeOffer = () => request<Cart>(ENDPOINTS.cartOffer, { method: 'DELETE' });

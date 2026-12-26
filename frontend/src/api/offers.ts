import { request } from './http';
import type { Cart, CartOffer, Offer } from './types';

export const getOffers = () => request<Offer[]>('/api/offers');
export const getCartOffer = () => request<CartOffer | null>('/api/cart/offer');
export const applyOffer = () => request<Cart>('/api/cart/offer', { method: 'POST' });
export const removeOffer = () => request<Cart>('/api/cart/offer', { method: 'DELETE' });

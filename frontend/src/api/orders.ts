import { request } from './http';
import type { Order, PlaceOrderResult } from './types';

export const placeOrder = (confirmationId: string) =>
  request<PlaceOrderResult>('/api/orders', {
    method: 'POST',
    body: { confirmation_id: confirmationId },
  });

export const listOrders = () => request<Order[]>('/api/orders');

export const getOrder = (orderId: string) =>
  request<Order>(`/api/orders/${encodeURIComponent(orderId)}`);

export const cancelOrder = (orderId: string) =>
  request<Order>(`/api/orders/${encodeURIComponent(orderId)}/cancel`, { method: 'POST' });

export const orderEventsUrl = (orderId: string) =>
  `/api/orders/${encodeURIComponent(orderId)}/events`;

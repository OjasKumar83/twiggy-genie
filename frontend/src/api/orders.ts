import { apiUrl } from '../lib/config';
import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { Order, PlaceOrderResult } from './types';

export const placeOrder = (confirmationId: string) =>
  request<PlaceOrderResult>(ENDPOINTS.orders, {
    method: 'POST',
    body: { confirmation_id: confirmationId },
  });

export const listOrders = () => request<Order[]>(ENDPOINTS.orders);

export const getOrder = (orderId: string) =>
  request<Order>(ENDPOINTS.order(orderId));

export const cancelOrder = (orderId: string) =>
  request<Order>(ENDPOINTS.cancelOrder(orderId), { method: 'POST' });

export const orderEventsUrl = (orderId: string) => apiUrl(ENDPOINTS.orderEvents(orderId));

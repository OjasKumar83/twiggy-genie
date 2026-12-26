import { request } from './http';
import type { SavedDish } from './types';

export const getSaved = () => request<SavedDish[]>('/api/saved');
const path = (dishId: string) => `/api/saved/${encodeURIComponent(dishId)}`;
export const saveDish = (dishId: string) => request<void>(path(dishId), { method: 'PUT' });
export const unsaveDish = (dishId: string) => request<void>(path(dishId), { method: 'DELETE' });

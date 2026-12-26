import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { SavedDish } from './types';

export const getSaved = () => request<SavedDish[]>(ENDPOINTS.saved);
export const saveDish = (dishId: string) => request<void>(ENDPOINTS.savedDish(dishId), { method: 'PUT' });
export const unsaveDish = (dishId: string) => request<void>(ENDPOINTS.savedDish(dishId), { method: 'DELETE' });

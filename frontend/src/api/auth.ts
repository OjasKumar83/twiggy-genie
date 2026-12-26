import { ENDPOINTS } from './endpoints';
import { request } from './http';
import type { McpToken, ProfileChanges, SignupInput, User } from './types';

export const getMe = () => request<User>(ENDPOINTS.me);

export const signup = (input: SignupInput) =>
  request<User>(ENDPOINTS.signup, { method: 'POST', body: input });

export const login = (email: string, password: string) =>
  request<User>(ENDPOINTS.login, { method: 'POST', body: { email, password } });

export const logout = () => request<void>(ENDPOINTS.logout, { method: 'POST' });

export const updateMe = (changes: ProfileChanges) =>
  request<User>(ENDPOINTS.me, { method: 'PATCH', body: changes });

export const createMcpToken = () => request<McpToken>(ENDPOINTS.mcpToken, { method: 'POST' });

/** Disconnects every AI app and signs out other devices; this browser stays signed in. */
export const revokeTokens = () => request<User>(ENDPOINTS.revokeTokens, { method: 'POST' });

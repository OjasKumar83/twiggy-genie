import { request } from './http';
import type { McpToken, ProfileChanges, SignupInput, User } from './types';

export const getMe = () => request<User>('/api/auth/me');

export const signup = (input: SignupInput) =>
  request<User>('/api/auth/signup', { method: 'POST', body: input });

export const login = (email: string, password: string) =>
  request<User>('/api/auth/login', { method: 'POST', body: { email, password } });

export const logout = () => request<void>('/api/auth/logout', { method: 'POST' });

export const updateMe = (changes: ProfileChanges) =>
  request<User>('/api/auth/me', { method: 'PATCH', body: changes });

export const createMcpToken = () => request<McpToken>('/api/auth/mcp-token', { method: 'POST' });

/** Disconnects every AI app and signs out other devices; this browser stays signed in. */
export const revokeTokens = () => request<User>('/api/auth/revoke-tokens', { method: 'POST' });

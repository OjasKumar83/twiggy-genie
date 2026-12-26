/** Every address this website depends on. Set them in .env; .env.example explains each one. */

const { VITE_BASE_URL, VITE_API_PREFIX, BASE_URL, DEV } = import.meta.env;

const trimSlashes = (text: string) => text.trim().replace(/^\/+|\/+$/g, '');

/** "http://localhost:8000/" and "/api/" -> "http://localhost:8000/api" */
export function joinApiRoot(baseUrl: string, prefix: string): string {
  const path = trimSlashes(prefix);
  return trimSlashes(baseUrl) + (path && `/${path}`);
}

/** An empty base URL means the backend answers at the same address as this website. */
const API_ROOT = joinApiRoot(VITE_BASE_URL ?? (DEV ? 'http://localhost:8000' : ''), VITE_API_PREFIX ?? '/api');

export const apiUrl = (path: string) => API_ROOT + path;

/** The folder this website is served from: "/" unless VITE_APP_PATH says otherwise. Ends with a slash. */
export const APP_PATH = BASE_URL;

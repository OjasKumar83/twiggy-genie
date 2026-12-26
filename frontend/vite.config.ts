import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  const target = env.VITE_API_TARGET ?? 'http://127.0.0.1:8000';
  // /mcp is proxied too, so the address shown on the profile page works in development.
  const proxy = { '/api': { target }, '/mcp': { target } };
  return {
    plugins: [react()],
    build: {
      // Libraries change rarely, so they get their own long-cached file.
      rolldownOptions: { output: { codeSplitting: { groups: [{ name: 'vendor', test: /node_modules.*\.[cm]?js$/ }] } } },
    },
    // The credits page reads docs/ASSETS.md, one folder up.
    server: { port: 5173, proxy, fs: { allow: ['.', '../docs'] } },
    preview: { port: 4173, proxy },
  };
});

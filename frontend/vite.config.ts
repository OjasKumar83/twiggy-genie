import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  return {
    base: env.VITE_APP_PATH || '/',
    plugins: [react()],
    build: {
      // Libraries change rarely, so they get their own long-cached file.
      rolldownOptions: { output: { codeSplitting: { groups: [{ name: 'vendor', test: /node_modules.*\.[cm]?js$/ }] } } },
    },
    // The credits page reads docs/ASSETS.md, one folder up.
    server: { port: 5173, fs: { allow: ['.', '../docs'] } },
    preview: { port: 4173 },
  };
});

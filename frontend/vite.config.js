import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Build straight into the backend so FastAPI can serve the app (one service).
// In dev, `npm run dev` proxies /api calls to the FastAPI server on :8000.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: '../backend/static',
    emptyOutDir: true,
  },
  server: {
    host: true, // reachable from a phone on the same Wi-Fi
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
});

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Vite builds directly into backend/static so FastAPI can serve the entire app
 * as a single Cloud Run service, while proxying /api during local dev.
 */
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "../backend/static",
    emptyOutDir: true,
  },
  server: {
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The app calls the API at /api/*. In the built image, Nginx serves the static
// files and proxies /api to the FastAPI service, so the frontend uses a
// same-origin relative base URL and needs no CORS or hardcoded host.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    // For `npm run dev` outside Docker, proxy API calls to a local API.
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
  },
});

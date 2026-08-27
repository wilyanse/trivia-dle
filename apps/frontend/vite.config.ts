import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  // When VITE_API_BASE_URL is set, the client calls that origin directly.
  // Otherwise it calls same-origin `/api/*` (prod/CDN shape) and, in dev, we
  // proxy `/api` to the local backend so there are no CORS hoops.
  const proxyTarget = env.VITE_DEV_API_PROXY || "http://localhost:8000";
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: env.VITE_API_BASE_URL
        ? undefined
        : { "/api": { target: proxyTarget, changeOrigin: true } },
    },
  };
});

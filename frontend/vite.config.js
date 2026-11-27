import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, /api and /images are forwarded to the FastAPI backend.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/images": "http://127.0.0.1:8000",
    },
  },
});

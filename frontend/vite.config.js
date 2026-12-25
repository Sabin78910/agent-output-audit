import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // Send /api calls to FastAPI, so the browser sees one origin and needs no CORS setup.
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
});

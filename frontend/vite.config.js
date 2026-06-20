import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// React plugin enables JSX transform + Fast Refresh (HMR) for components.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
  },
});

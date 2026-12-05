import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Build output goes to `dashboard/dist`, which is served by the backend
// (Settings.dashboard_dist). No extra copy step.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
  },
});

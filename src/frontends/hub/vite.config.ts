import { defineConfig } from "vite";

export default defineConfig({
  envDir: false,
  publicDir: false,
  build: { license: { fileName: "assets/licenses.md" } },
});

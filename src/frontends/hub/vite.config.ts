import { readFileSync } from "node:fs";
import { defineConfig } from "vite";

export default defineConfig({
  envDir: false,
  publicDir: false,
  build: { license: { fileName: "assets/licenses.md" } },
  server: { fs: { allow: [".", "../../../docs/assets"] } },
  plugins: [{
    name: "selawik-license",
    generateBundle() {
      this.emitFile({
        type: "asset",
        fileName: "assets/selawik-license.txt",
        source: readFileSync(new URL(import.meta.resolve("@fontsource/selawik/LICENSE"))),
      });
    },
  }],
});

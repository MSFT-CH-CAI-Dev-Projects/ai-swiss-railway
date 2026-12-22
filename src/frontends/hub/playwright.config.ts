import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:4173";

export default defineConfig({
  testDir: "./tests/browser",
  testMatch: "**/*.pw.ts",
  outputDir: "./node_modules/.playwright-results",
  fullyParallel: true,
  use: { baseURL, reducedMotion: "reduce", locale: "de-CH", timezoneId: "Europe/Zurich" },
  webServer: {
    command: "vite --host 127.0.0.1 --port 4173 --strictPort",
    url: baseURL,
  },
});

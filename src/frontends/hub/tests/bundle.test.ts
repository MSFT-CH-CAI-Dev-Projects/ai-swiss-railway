import { build } from "vite";
import { expect, test } from "vitest";

test("the production entry loads only assets shipped with the hub", async () => {
  const result = await build({ build: { write: false }, logLevel: "silent" });
  if (Array.isArray(result) || !("output" in result)) {
    throw new Error("Expected one production bundle");
  }
  const files = result.output;
  const index = files.find((file) => file.fileName === "index.html");
  if (index?.type !== "asset") {
    throw new Error("Missing production index.html");
  }

  const urls = Array.from(
    String(index.source).matchAll(/(?:src|href)="([^"]+)"/g),
    (match) => match[1],
  );
  expect(urls.length).toBeGreaterThan(0);
  const packaged = files.map((file) => `/${file.fileName}`);
  for (const url of urls) {
    expect(packaged).toContain(url);
  }
});

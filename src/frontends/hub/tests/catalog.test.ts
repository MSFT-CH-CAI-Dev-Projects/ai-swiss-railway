import { afterEach, expect, test, vi } from "vitest";
import { loadCatalog, resolveCatalog, type Registration } from "../src/catalog";

const copy = { title: "Test", summary: "Test" };
const registration = (id: Registration["id"]): Registration => ({
  id,
  copy: { de: copy, fr: copy, it: copy, en: copy },
  view: () => null,
  unreviewedContent: true,
});
const registry = [registration("uc-901"), registration("uc-902")];

test("an empty catalog is valid and lists nothing", () => {
  expect(resolveCatalog([], registry)).toEqual([]);
});

test("keeps the API order and puts perspectives in the hub order", () => {
  const demos = resolveCatalog([
    { id: "uc-902", perspectives: ["transport"] },
    { id: "uc-901", perspectives: ["transport", "infrastructure"] },
  ], registry);
  expect(demos.map(({ id, perspectives }) => [id, perspectives])).toEqual([
    ["uc-902", ["transport"]],
    ["uc-901", ["infrastructure", "transport"]],
  ]);
});

test.each([
  ["not a list", {}],
  ["an unregistered demo", [{ id: "uc-999", perspectives: ["transport"] }]],
  ["a duplicate demo", [
    { id: "uc-901", perspectives: ["transport"] },
    { id: "uc-901", perspectives: ["transport"] },
  ]],
  ["no perspective", [{ id: "uc-901", perspectives: [] }]],
  ["an unknown perspective", [{ id: "uc-901", perspectives: ["transport", "passenger"] }]],
  ["a theme as perspective", [{ id: "uc-901", perspectives: ["sbb-inspired"] }]],
  ["a repeated perspective", [{ id: "uc-901", perspectives: ["transport", "transport"] }]],
])("rejects %s", (_, data) => {
  expect(() => resolveCatalog(data, registry)).toThrow();
});

afterEach(() => vi.unstubAllGlobals());

test.each([
  [new Response("[]"), { status: "ready", demos: [] }],
  [new Response(null, { status: 503 }), { status: "error" }],
  [new Response(null, { status: 403 }), { status: "forbidden" }],
])("tells an empty catalog apart from failed and denied requests", async (response, state) => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response));
  expect(await loadCatalog(registry, new AbortController().signal)).toEqual(state);
});

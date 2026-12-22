import type { ComponentType } from "react";
import type { Language } from "./messages";

export const perspectiveIds = ["infrastructure", "transport"] as const;
export type Perspective = (typeof perspectiveIds)[number];
export type DemoProps = { language: Language; perspective: Perspective };
export type Registration = {
  id: `uc-${string}`;
  copy: Record<Language, { title: string; summary: string }>;
  view: ComponentType<DemoProps>;
  unreviewedContent: boolean;
};
export type Demo = Registration & {
  perspectives: readonly [Perspective, ...Perspective[]];
};

export function resolveCatalog(data: unknown, registry: readonly Registration[]): Demo[] {
  if (!Array.isArray(data)) throw new Error("Invalid catalog");
  const remaining = new Map<string, Registration>(registry.map((demo) => [demo.id, demo]));
  return data.map((entry: unknown) => {
    if (
      !entry || typeof entry !== "object" ||
      !("id" in entry) || typeof entry.id !== "string" ||
      !("perspectives" in entry) || !Array.isArray(entry.perspectives)
    ) {
      throw new Error("Invalid demo descriptor");
    }
    const demo = remaining.get(entry.id);
    if (!demo) throw new Error("Unknown or duplicate demo");
    remaining.delete(entry.id);
    const listed: unknown[] = entry.perspectives;
    const [first, ...others] = perspectiveIds.filter((id) => listed.includes(id));
    if (!first || listed.length !== others.length + 1) {
      throw new Error("Invalid demo perspectives");
    }
    return { ...demo, perspectives: [first, ...others] };
  });
}

export type CatalogState =
  | { status: "loading" | "error" | "forbidden" }
  | { status: "ready"; demos: Demo[] };

export async function loadCatalog(
  registry: readonly Registration[],
  signal: AbortSignal,
): Promise<CatalogState> {
  const response = await fetch("/api/demos", { redirect: "manual", cache: "no-store", signal });
  if (response.type === "opaqueredirect" || response.status === 401) {
    window.location.replace("/.auth/login/aad?post_login_redirect_uri=/");
    return { status: "loading" };
  }
  if (response.status === 403) return { status: "forbidden" };
  if (!response.ok) return { status: "error" };
  return { status: "ready", demos: resolveCatalog(await response.json(), registry) };
}

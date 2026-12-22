import { languages, themes, type Language, type Theme } from "./messages";

// Presentation preferences only (HUB-014). Never store demo data or identity here (HUB-018).
const keys = { language: "hub.language", theme: "hub.theme" } as const;

function read<T extends string>(key: string, allowed: readonly T[], fallback: T): T {
  try {
    const value = window.localStorage.getItem(key);
    return allowed.find((option) => option === value) ?? fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Storage can be disabled; the choice then lasts for this page only.
  }
}

export const storedLanguage = () =>
  read(keys.language, Object.keys(languages) as Language[], "de");
export const storedTheme = () => read<Theme>(keys.theme, themes, "sbb-inspired");
export const storeLanguage = (language: Language) => write(keys.language, language);
export const storeTheme = (theme: Theme) => write(keys.theme, theme);

import type { Registration } from "../catalog";
import { languages, type Language } from "../messages";
import { Incident } from "./Incident";
import { text } from "./text";

export const uc001: Registration = {
  id: "uc-001",
  view: Incident,
  unreviewedContent: true,
  copy: Object.fromEntries(
    (Object.keys(languages) as Language[]).map((language) => [
      language,
      { title: text[language].title, summary: text[language].summary },
    ]),
  ) as Registration["copy"],
};

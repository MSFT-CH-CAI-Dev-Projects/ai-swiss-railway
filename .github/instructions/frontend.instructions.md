---
applyTo: "src/frontends/**"
---

# Demo frontends

Read the perspectives, languages, labels, formats, and visual character from `docs/hub-profile.md`.

These rules put the hub requirements in `docs/hub-requirements.md` into practice, mainly HUB-002 to HUB-011, HUB-014 and HUB-017 to HUB-019. If a rule here and a requirement disagree, ask the user and fix the one that is wrong.

- **Design quality is a requirement.** The hub must look deliberately designed, inspired by premium product websites with the visual character set in the hub profile, not like a generic AI-generated UI. Before creating or restyling a page, screen, or component, use the `frontend-design` skill. Use only the shared design tokens and components; don't add one-off colors, font sizes, or spacing.
- **Languages:** Every user-facing string must be available in every language in the hub profile. Keep strings in translation resources rather than in components, and let the presenter switch language at runtime. Use the profile's default language unless the use case spec says otherwise. Send the selected language to the backend so AI output matches it.
- **Presentation themes (HUB-014):** Use a keyboard-accessible switch for the profile's two colour modes. Use only colour names in labels, identifiers, saved preferences, tests and documentation. Never link a mode to an operator. Apply shared design tokens across the hub and retain the theme during navigation. Use original styling, not third-party assets. Preserve contrast, the demo notice, language, case, drafts and perspective. Never use the theme as a perspective, an AI input or an access control.
- **Always show the perspective.** Every demo screen shows which perspective from the hub profile is active.
  - Use the perspective indicator from the `frontend-design` skill: a label, an icon, and the perspective accent color. Never rely on color alone.
  - Place it in the header so it stays visible while scrolling and at every screen width.
  - When the use case supports more than one perspective, use the perspective switch instead of the indicator so the presenter can switch at runtime. Its selected segment is the indicator, so there is only one perspective control in the header. Switching changes the selected segment, content, and reviewer role together and keeps the open case and language.
  - Use the translated perspective labels from the hub profile.
  - Send the selected perspective ID to the backend with the language, so AI output matches the perspective shown.
  - Shared pages, such as the hub landing page, label each use case with the perspectives it supports instead of showing a current view.
- **Mark AI output clearly.** Label generated content as AI-generated, show the sources or inputs it is based on when available, and give the user an explicit step to review, edit, accept, or reject it. Name the role that reviews it in the current perspective, using the reviewing roles in the hub profile. Never present AI output as one of the protected decisions in the hub profile.
- **Show that data is synthetic.** Display a visible "Synthetic demo data" notice on every demo screen. Where the fixtures were made with AI and not reviewed by a railway expert, say both in the selected language and update the notice when the documented review changes (HUB-019).
- **Images (HUB-021):** Generate images when they help, following the imagery in the hub profile. Put hub-wide images in `docs/assets/`, add them to the image build allowlist in `.dockerignore` and `infra/Dockerfile`, and register every file in `docs/assets/README.md`.
- **EU processing (HUB-015):** Before the triggering action, at the affected step and in its result, highlight the exact workflow step, service, data sent and kept in Switzerland, EU destination, reason, returned data and retention. Translate the notice, distinguish potential zonal processing from known transfers and never imply a live transfer in a replay. Check all languages and both themes.
- **Presenting screens (HUB-017):** Check both themes on laptops from 1366 × 768 upwards and at 1920 × 1080 on a projector without horizontal scrolling or cut-off content. Tablets and phones are out of scope.
- **No tracking (HUB-018):** No usage analytics, tracking scripts or per-user telemetry. Keep demo state in the browser session unless the spec says otherwise.
- **Clarity:** Use calm, uncluttered layouts with readable type, sufficient contrast, and status shown by more than color alone. Follow the date, time, number, and currency formats in the hub profile. Target WCAG 2.2 AA.
- When the Playwright MCP server is available, use it to check the UI in a browser after visible changes, including at least one non-default language.

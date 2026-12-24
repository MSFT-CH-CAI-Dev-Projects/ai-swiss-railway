# Hub design system

The [shell design brief](implementation/hub-foundation.md#shell-design-brief) separates the showcase from the workspace. Both use the [shared tokens](../src/frontends/hub/src/tokens.css) and [components](../src/frontends/hub/src/components.tsx), and follow the [frontend-design skill](../.github/skills/frontend-design/SKILL.md) and its [reference](../.github/skills/frontend-design/reference.md). Keep UI copy in the [translation resources](../src/frontends/hub/src/messages.ts) in German, French, Italian and English, not in CSS or components. German copy uses Swiss Standard German with `ss`, never `ß`.

## Navigation

The sticky navigation holds the hub mark and name, the synthetic-data notice, the theme switch with its «Independent demo» note, and the language switch. On demo routes, a second row holds the way back to the catalog and the perspective control, and a 3 px rule in the perspective accent runs along the bottom of the header. The hub mark is an original drawing of a track junction in the theme's signature colour. Selected segments use a white thumb and a hairline, never Azure blue, which is reserved for AI output.

## Presentation themes

The root element carries `data-theme="red"` (default) or `data-theme="green"` (HUB-014). RED uses signal red on white with charcoal text. GREEN uses lime for the mark and accents, with deep blue for actions and the symbol on the mark. Lime alone has too little contrast against white for text or controls. Each swatch shares its colour with the corresponding signature in [tokens.css](../src/frontends/hub/src/tokens.css). Azure blue, perspective accents and status colours stay the same so AI output and perspectives remain recognisable. Both modes use original artwork and the shared Microsoft font stack.

The theme switch uses the [localized colour labels](hub-profile.md#visual-character) and a swatch for each mode. The «Independent demo» note sits next to it in the selected language. The browser saves only `red` or `green` in `localStorage` (`hub.theme`), replacing an obsolete preference with `red` on load. Language is stored separately (`hub.language`). These are preferences, not tracking (HUB-018). Switching never changes the language, perspective, open case, draft or review state.

## Showcase

The landing page is a hero statement: a short eyebrow with the one signature accent, a two-tone headline, one lead sentence, the two perspectives with their icon and scope, one pill action to the catalog, and the [hero image](assets/readme-hero.jpg). The catalog below is a list, not a grid of promotional tiles. Each row names the demo, describes the task and shows its supported perspectives. A valid empty list, a loading request, a failure with a retry action and denied access are different states. Don't show unreleased demos.

## Workspace

- **Perspectives.** Infrastructure uses a track-split icon and ochre (`--persp-a`); Transport uses a train-front icon and teal (`--persp-b`). Show one indicator for a single perspective, or one segmented switch for two, never both. The selected segment supplies the indicator styling and the header rule. The selection is kept while moving between demos.
- **Case state.** Keep case state in the mounted demo, not in a component keyed by language, theme or perspective. Use the [Swiss formatters](../src/frontends/hub/src/format.ts): `22.12.2026`, `14:05`, `1'250.50`, `CHF 1'250.50` and delays such as `+7 min`.
- **AI output.** `ReviewPanel` shows the localized AI-draft label in Azure blue, a timestamp, at least one source, the reviewing role, a decision-support note and Accept, Edit and Reject as equal-weight actions. It stays "Not yet reviewed" until the named role takes one of them. The demo owns the review state. A review never stands in for a protected decision from the [hub profile](hub-profile.md).
- **Unreviewed content.** Set `unreviewedContent` in the registration when the demo shows AI-made content that no railway expert reviewed. The shell then shows the translated statement below the title (HUB-019).
- **Layout.** Use `.split` for a main column next to a 360–420 px AI panel, `.panel` for input surfaces, `.field` for labelled controls and `.facts` for key values.
- **Incident demos.** UC-001 adds patterns that later incident demos can reuse:
  - An incident frame above the views, with segmented case and mode controls, a reset, the scenario clock and a numbered beat row. Reached beats are buttons that go back; the current beat carries `aria-current="step"`.
  - Evidence IDs such as O1 in Azure blue. Selecting one highlights its record field and outlines its image region. "Cited" chips on record values name the evidence that uses them.
  - Person actions in the main column, never in the AI panel, and the reviewer note naming who acts. Rows use compact buttons and replace them with a green "done" chip with the scenario time.
  - Panels for later steps appear only once their step can happen, so the first screen shows the alarm and the comparison.
  - Contract text that stays in English, such as event packages, carries `lang="en"`, and its field labels are translated.
  - A card board for proposals that people accept one by one: each bundle is a `.panel`, and each card an `article` with a status chip that carries text, not only colour. Cards show before and after as `.facts`, checks as a list of code, name, value and a result word for anything that doesn't pass, and evidence drawers (`details`) for the solver option and the planned duty. Rejected and replaced cards collapse into «earlier cards», and long timetables collapse behind a count.
  - The agent's choices sit in the AI panel without action buttons; the dispatchers accept and sign off in the main column, and the rule-only comparison stays visible next to them.

## Tokens and checks

Use Segoe UI where installed, otherwise the bundled Microsoft Selawik Regular and Semibold. The production build includes the Selawik licence under `assets/selawik-license.txt`. Only the display heading uses the large scale. Keep type, spacing, surfaces, radii and motion in the token file. On short laptop screens such as 1366 × 768, the hero uses a 60 px headline and smaller section gaps. The short mode labels leave room for the «Independent demo» note on one line in all four languages.

## Adding a demo

Register its ID, translated title and summary, `unreviewedContent` flag and React view in [the entry point](../src/frontends/hub/src/main.tsx). List the matching ID and supported perspectives in the [catalog API](../src/backends/hub-api/src/hub_api/main.py), and add the ID to `PUBLISHED` there only when the demo is ready. Until then, only the local `--preview` flag lists it. The URL is `/demos/uc-NNN`. The view receives `language` and `perspective` as props; pass both to AI requests. A mismatched catalog and bundle show a retryable error rather than a broken link.

Check the four languages in both themes at 1366 × 768 and 1920 × 1080 (HUB-017). Check keyboard focus, contrast, reduced motion and status text without colour. The [test-only registrations](../src/frontends/hub/tests/browser/fixture.tsx) aren't shipped routes.

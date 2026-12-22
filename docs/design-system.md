# Hub design system

The [shell design brief](implementation/hub-foundation.md#shell-design-brief) separates the showcase from the workspace. Both use the [shared tokens](../src/frontends/hub/src/tokens.css) and [components](../src/frontends/hub/src/components.tsx), and follow the [frontend-design skill](../.github/skills/frontend-design/SKILL.md) and its [reference](../.github/skills/frontend-design/reference.md). Keep UI copy in the [translation resources](../src/frontends/hub/src/messages.ts) in German, French, Italian and English, not in CSS or components. German copy uses Swiss Standard German with `ss`, never `ß`.

## Navigation

The sticky navigation holds the hub mark and name, the synthetic-data notice, the theme switch with its «Independent demo» note, and the language switch. On demo routes, a second row holds the way back to the catalog and the perspective control, and a 3 px rule in the perspective accent runs along the bottom of the header. The hub mark is an original drawing of a track junction in the theme's signature colour. Selected segments use a white thumb and a hairline, never Azure blue, which is reserved for AI output.

## Presentation themes

The root element carries `data-theme="sbb-inspired"` (default) or `data-theme="bls-inspired"` (HUB-014). Each theme changes only the surface, ink, line, action, focus and signature tokens in [tokens.css](../src/frontends/hub/src/tokens.css), using the original values from the reference. Azure blue, perspective accents and status colours are the same in both themes, so AI output and perspectives stay recognisable. Never add the companies' logos, pictograms, icons, fonts or layouts; both themes keep the Microsoft font stack.

The theme switch is a pill segmented control with the localized theme labels and a swatch for each theme. The «Independent demo» note sits next to it in the selected language, and the footer disclaimer repeats that the hub isn't affiliated with any railway company. The choice is stored in `localStorage` (`hub.theme`) as a preference, not tracking (HUB-018), together with the language (`hub.language`). Switching never changes the language, perspective, open case, draft or review state.

## Showcase

The landing page is a hero statement: a short eyebrow with the one signature accent, a two-tone headline, one lead sentence, the two perspectives with their icon and scope, one pill action to the catalog, and the [hero image](assets/readme-hero.jpg). The catalog below is a list, not a grid of promotional tiles. Each row names the demo, describes the task and shows its supported perspectives. A valid empty list, a loading request, a failure with a retry action and denied access are different states. Don't show unreleased demos.

## Workspace

- **Perspectives.** Infrastructure uses a track-split icon and ochre (`--persp-a`); Transport uses a train-front icon and teal (`--persp-b`). Show one indicator for a single perspective, or one segmented switch for two, never both. The selected segment supplies the indicator styling and the header rule. The selection is kept while moving between demos.
- **Case state.** Keep case state in the mounted demo, not in a component keyed by language, theme or perspective. Use the [Swiss formatters](../src/frontends/hub/src/format.ts): `22.12.2026`, `14:05`, `1'250.50`, `CHF 1'250.50` and delays such as `+7 min`.
- **AI output.** `ReviewPanel` shows the localized AI-draft label in Azure blue, a timestamp, at least one source, the reviewing role, a decision-support note and Accept, Edit and Reject as equal-weight actions. It stays "Not yet reviewed" until the named role takes one of them. The demo owns the review state. A review never stands in for a protected decision from the [hub profile](hub-profile.md).
- **Unreviewed content.** Set `unreviewedContent` in the registration when the demo shows AI-made content that no railway expert reviewed. The shell then shows the translated statement below the title (HUB-019).
- **Layout.** Use `.split` for a main column next to a 360–420 px AI panel, `.panel` for input surfaces, `.field` for labelled controls and `.facts` for key values.

## Tokens and checks

Use Segoe UI where installed, otherwise the bundled Microsoft Selawik Regular and Semibold. The production build includes the Selawik licence under `assets/selawik-license.txt`. Only the display heading uses the large scale. Keep type, spacing, surfaces, radii and motion in the token file. On short laptop screens such as 1366 × 768, the hero uses a 60 px headline and smaller section gaps, and the «Independent demo» note wraps onto two lines so the navigation stays on one row in French.

## Adding a demo

Register its ID, translated title and summary, `unreviewedContent` flag and React view in [the entry point](../src/frontends/hub/src/main.tsx). Publish the matching ID and supported perspectives in the [catalog API](../src/backends/hub-api/src/hub_api/main.py) only when the demo is ready. The URL is `/demos/uc-NNN`. The view receives `language` and `perspective` as props; pass both to AI requests. A mismatched catalog and bundle show a retryable error rather than a broken link.

Check the four languages in both themes at 1366 × 768 and 1920 × 1080 (HUB-017). Check keyboard focus, contrast, reduced motion and status text without colour. The [test-only registrations](../src/frontends/hub/tests/browser/fixture.tsx) aren't shipped routes.

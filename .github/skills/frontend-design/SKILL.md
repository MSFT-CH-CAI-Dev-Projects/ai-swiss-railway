---
name: frontend-design
description: Design and build distinctive, polished UI for this AI demo hub instead of generic AI-generated layouts. Use when creating, redesigning, restyling, or reviewing any page, screen, component, layout, design token, or visual asset in src/frontends/.
---

# Frontend design

The hub must feel deliberately designed. Aim for the calm precision of the best premium product websites, with a Microsoft Azure character plus the visual character set in `docs/hub-profile.md`. Generic AI-generated UI undermines the message that AI can be used with care, so treat visual quality as a requirement, not a polish step.

Read the perspectives, languages, formats, and visual character from `docs/hub-profile.md`. This skill explains how to get that result. [reference.md](./reference.md) holds the measured design patterns and the starter tokens (type scale, colors, spacing, radii, shadows, motion, component specs). Read both before building the design foundation or a new kind of screen.

## The principles, and how to apply them

Well-designed sites differ in style but share a handful of mechanics. Apply each one deliberately.

1. **Type is the main visual element.** Premium pages rely on large, tightly set headlines rather than decoration.
   - Make the display size 3.5–5× the body size. A shy 32 px headline over 16 px body text looks generic; 56–80 px over 17 px looks intentional.
   - Tighten tracking as size grows: about −0.02 em for display text, about −0.012 em for headlines, and 0 for body text.
   - Tighten line-height as size grows: 1.05 for display, 1.47 for body.
   - Use regular to semibold weights (400–600). Never use 800–900, and never use bold body text for emphasis.
   - Limit each view to four font sizes at most.
2. **One idea per view, said in few words.**
   - Each showcase section makes one statement: a headline of 2–8 words, one supporting sentence, and one or two actions.
   - Keep showcase heroes under about 60 words above the fold. Calm sites measured 48–61 words; busy ones measured over 100.
   - Copy is specific and factual, taken from the use case spec ("Discharge letter draft in 40 seconds, reviewed by the attending physician"). Avoid slogans.
3. **Space is the layout tool.** Hierarchy comes from space before borders, boxes, or color.
   - Use `--section-pad` (64–144 px) between showcase sections.
   - Keep copy columns at 680 px at most.
   - Leave visible empty space around the single most important element.
   - Group by proximity: related items 8–16 px apart, unrelated groups 48 px or more apart.
4. **Surfaces, not shadows, create structure.**
   - Alternate section backgrounds (white, `--surface-soft`, and an occasional dark `--surface-inverse` section) to pace the scroll.
   - Cards sit on a contrasting surface or a 1 px hairline.
   - Reserve shadows for elements that genuinely float, such as menus, popovers, and dialogs.
5. **Restraint with color, with each color doing one job.**
   - The interface is 90 % neutral.
   - The theme's action colour (`--action`) means "you can act here." Azure blue marks AI output, the same in both presentation themes.
   - The signature accent (`--signature`) is the hub mark plus at most one accent moment per page, such as an eyebrow or a key number. Its values differ per presentation theme (HUB-014).
   - Semantic colors are reserved for status.
   - Perspective accents (`--persp-a`, `--persp-b`, one per perspective in the hub profile) only mark which perspective is shown. Use them in the perspective indicator and its header rule, never for actions or status.
   - Neutrals are slightly tinted, never pure `#000`/`#808080`.
6. **Show the real thing.**
   - The strongest pages show the product itself: the actual app as the hero, or the product shown large and cropped.
   - For our demos, show the real demo screen with synthetic data, framed and large, rather than abstract illustrations.
   - Atmospheric imagery follows the imagery theme in the hub profile and the hero image in `docs/assets/`, if one exists. Generate new images whenever they help, without asking first, and register each in `docs/assets/README.md` (HUB-021).
7. **Motion explains, then gets out of the way.**
   - Use 120 ms for feedback, 240 ms for state changes, and 600 ms with a strong ease-out for one-time reveals of 16–24 px.
   - Nothing loops, bounces, or parallaxes.
   - Everything collapses under `prefers-reduced-motion`.
8. **Precision in the details.**
   - Align everything to one grid and the 4/8 px spacing scale.
   - Use tabular numerals for values.
   - Use the date, time, number, currency, and spelling conventions from the hub profile.
   - Use sentence-case headings and real typographic quotes. Make sure labels in the longest supported language fit.

## Two kinds of surfaces

| | **Showcase** (hub landing, use case intro pages) | **Workspace** (the demo tool itself) |
| --- | --- | --- |
| Reference feel | Premium product storytelling pages | Focused productivity apps, Fluent 2, the Microsoft 365 apps |
| Type | Showcase scale: 44–80 px display, 17 px body | Workspace scale: 20 px titles, 14 px body, 13 px meta |
| Density | One idea per viewport, lots of space | Information-dense but calm, aligned on a tight grid |
| Shape | Pill CTAs, 28 px tiles | 8 px controls, 16 px panels, 1 px hairlines |
| Imagery | Large, full-bleed or cropped | Only the content itself; no decorative images |
| Motion | One-time reveals on scroll | Fast feedback and panel transitions only |

Never sacrifice the readability of domain information (see the UI density priority in the hub profile) for visual effect.

## Showcase page recipes

Compose showcase pages from these patterns instead of inventing a new layout each time. Each pattern fills one section.

- **Hero statement.** Centered or left-aligned display headline, one lead sentence in `--ink-secondary`, a pill primary button, and a secondary text link with a chevron. Below them, a large framed screenshot of the demo or one atmospheric image.
- **Two-tone headline.** The first phrase in `--ink`, the continuation in `--ink-secondary` within the same sentence: "Discharge letters, drafted. Reviewed by your team in minutes." Use it for section intros; it replaces a separate subtitle.
- **Eyebrow and headline.** A small semibold eyebrow (the use case or department) directly above a large headline, left-aligned, with the action aligned to the right on the same baseline.
- **Statement paragraph.** One centered 24–32 px paragraph of two to four lines in generous white space. Use it once per page to explain the "why".
- **Tile rail.** Large `--radius-tile` cards with soft tinted backgrounds, each with a short headline top-left and media bleeding off the bottom edge. Let the last card cut off at the viewport edge to signal horizontal scrolling.
- **Stats row.** Three or four big numbers with small labels, as on product spec pages. Only use figures stated in the use case spec, and label them as illustrative when they aren't measured.
- **Full-bleed moment.** One edge-to-edge image or dark section with text placed in the image's empty area. Use at most one per page.
- **Steps.** A numbered three-step flow (input, AI draft, human review) with short labels. It makes "a qualified person reviews" visible as part of the story.

A typical use case intro page is: hero statement, statement paragraph, steps, a tile rail or stats row, a full-bleed moment, and a final call to open the demo.

## Workspace screen recipe

- **Layout.**
  - Left navigation (about 240 px, collapsible).
  - A main column with the record or input (max about 760 px for reading).
  - An optional right panel (360–420 px) for AI output, so source and draft can be read side by side.
- **Hierarchy.** A 20 px semibold page title, 13 px `--ink-tertiary` meta, and sections separated by space and one hairline rather than nested cards.
- **States.** Design empty, loading, streaming, error, and reviewed states for every AI interaction.
  - Streaming text appears progressively, with skeleton lines before the first token.
  - Keep layout shifts to a minimum.
- **Perspective.** Every screen shows the current perspective in the header with one control from [reference.md](./reference.md#component-specs). Use the perspective indicator when the use case has a single perspective. When it supports more than one, use the perspective switch instead: its selected segment is styled as the indicator. Never show both controls.
  - Switching keeps the layout, open case, and language. It changes only the content, the reviewer role, and the accent.
  - When a case has both sides (for example, one party's request and the other party's review of it), show the side that isn't selected only as a clearly labelled reference, never mixed into the current view.
- **AI output.** Always use the AI-output panel from [reference.md](./reference.md#component-specs): tinted surface, label, sources, and Accept, Edit, and Reject actions. It must look reviewable and provisional, never final.
- **Keyboard and focus.** A visible 2 px `--focus` focus ring with a 2 px offset, a logical tab order, and Esc to close panels.

## Avoid the generic AI look

Don't produce these unless a spec explicitly asks for them:

- Purple-to-blue or rainbow gradients, gradient text, glowing blobs, and mesh backgrounds.
- Glassmorphism on everything, or drop shadows on every card.
- Rows of identical cards with an icon, title, and two lines of text as the main layout.
- Sparkle (✨) or robot icons to signal AI.
- Dashboards filled with invented KPI tiles and charts that don't serve the scenario.
- Unmodified component-library defaults (for example, default shadcn/ui, Material, or Bootstrap styling) shipped as the final look.
- Everything centered, everything in boxes, every element with the same weight, or small headlines.
- Heavy 700–900 weights at display sizes, or all-caps headings.
- Placeholder copy such as "Unlock the power of AI" or "Revolutionize your industry".

## Fonts

Use Microsoft fonts on every device, never other vendors' fonts:

- **Font stack:** `"Segoe UI Variable Text", "Segoe UI", "Selawik", sans-serif`, with the Display optical size for headlines. Bundle Microsoft's open-source [Selawik](https://github.com/microsoft/Selawik) (SIL Open Font License) as the web font.
- **Licensing:** Don't serve Segoe UI as a web font. Its license only covers use on Windows.
- **Kerning:** Selawik lacks Segoe UI's kerning, which is why the tracking tokens are conservative. Check display headlines on a non-Windows browser.
- **Monospace:** Use Cascadia Mono when you need it, for example for codes or IDs.

## Process and effort budget

Most of the effort goes into the foundation once. Each new screen should then cost little extra.

1. **Brief.** Before coding a new screen, write a three-line brief in your plan, taken from the use case spec:
   - the surface type and audience,
   - its one message,
   - its primary action.

   Then pick the recipes you'll use.
2. **Foundation first.** If the tokens and core components from [reference.md](./reference.md) don't exist yet, build them before any screen and document them in `docs/design-system.md`. Don't introduce one-off colors, sizes, or spacing values in a screen.
3. **Build** with real synthetic content from `data/synthetic/`, never lorem ipsum, and first in the supported language with the longest labels (often German or French).
4. **Review visually.** When the Playwright MCP server is available, take screenshots at 1440 px and 390 px wide. Review them with the checklist below, including a squint test: blur your view and check that the one important thing still stands out.
5. **Stop after two review rounds.** If the result still falls short, report what remains and ask the user rather than iterating at length.

## Review checklist

- [ ] The view has one message and one primary action, and the showcase hero has about 60 words or fewer above the fold.
- [ ] The display headline is at least 3.5× the body size, uses tightened tracking, and stays at weight 600 or below.
- [ ] Each view uses no more than four font sizes and only tokens, with no one-off values.
- [ ] Structure comes from space and surfaces; shadows appear only on floating elements.
- [ ] The signature accent appears at most once per page; `--action` marks only interactive elements and Azure blue only AI output.
- [ ] Showcase pages are composed from the recipes, and workspace screens follow the workspace recipe.
- [ ] Nothing from the "Avoid the generic AI look" list is present.
- [ ] The layout works at 390 px and 1440 px, display type scales down to about 55–60 % on mobile, and labels in the longest supported language fit.
- [ ] AI output uses the AI-output panel with review actions and names the reviewing role, and the synthetic-data notice is visible.
- [ ] Every demo screen shows the current perspective (label, icon, and accent) at 390 px and 1440 px, using the indicator for one perspective or the switch for several, never both. Where several perspectives exist, the switch works and the selected segment, content, and reviewer role change together.
- [ ] Contrast meets WCAG 2.2 AA in both presentation themes, focus states are visible, and motion respects `prefers-reduced-motion`.
- [ ] Imagery is original or generated for this hub, with no real people, real organizations from the hub profile, or third-party brand assets, and every image file is in the asset register `docs/assets/README.md`.

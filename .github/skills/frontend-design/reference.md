# Frontend design reference

This file supports the [frontend-design skill](./SKILL.md). It has two parts:

1. [What well-designed sites actually do](#what-well-designed-sites-actually-do): measured observations.
2. [Starter tokens](#starter-tokens): the values to build the hub's foundation from.

The skill explains how to apply them.

## What well-designed sites actually do

These patterns come from measuring the computed styles of several highly regarded product and design-system websites, in a desktop browser (1440 × 900) and a mobile browser (390 × 844). They describe principles, not designs to copy. Never reuse another brand's fonts, assets, wording, or layouts.

### Page patterns

| Pattern | What it looks like |
| --- | --- |
| Centered product hero | A 56 px headline, one 21–28 px subline, one or two pill buttons, about 50 words above the fold. Sections alternate white, a soft grey, and black. No shadows. |
| Two-tone section heading | An accent-colored first phrase plus a grey continuation in the same sentence. Followed by a horizontally scrolling rail of large, color-tinted cards with 28 px radius. |
| Statement and eyebrow | A single centered 32 px statement paragraph in a lot of white space. Later, a small colored eyebrow above a huge left-aligned headline, with rounded media cards that bleed off the edge to invite scrolling. |
| Full-viewport sections | One photo or video per screen, a short title and subtitle, two CTAs, a row of big numbers with small labels, a near-monochrome palette, and minimal navigation. |
| Warm editorial | Warm off-white background, an 80 px regular-weight display headline with very tight tracking (−0.05 em). Feels premium without any gradients. |
| Semilight product story | 72 px semilight (weight 350) display text, full-bleed product photography with text in its free space, dark sections, and 120–160 px section padding. |
| Design-system site (Fluent 2) | Segoe UI, 600 weight headings, 40/52 px H1 tracked −0.04 em, small radii (2–8 px), soft two-layer shadows. The reference for workspace controls. |
| Long light headline | A long, left-aligned two-tone headline in light weight (300). Neutrals tinted toward the brand color (navy text, slate secondary). Soft, layered, tinted shadows. |
| Product UI as hero | The actual app is the hero image. Dense 13–15 px UI text, 1 px hairline borders instead of shadows, pill buttons, quick 100–160 ms transitions, and full `prefers-reduced-motion` support. |
| Swiss directness | Black and white, bold 50 px headlines, 40 px pill buttons, and a monospace accent face for labels. |

### Cross-site patterns

- **Display type is big, and tracking tightens as size grows.**
  - Headline-to-body size ratio across the measured sites: 3.3 (56 / 17 px), 4.7 (80 / 17 px), and 5.7 (80 / 14 px).
  - Letter-spacing:
    - Display: −0.015 em to −0.05 em.
    - Headlines: −0.005 to −0.02 em.
    - Body: about 0 (at most −0.02 em at 17 px).
- **Weight is restrained.** Headings use 600 on some sites, 350–400 at display sizes on others, and as light as 300. Nobody uses 800–900.
- **Line-height tightens with size.**
  - Display: 1.0–1.07 (for example 60/56 px, 83/80 px).
  - Body: 1.4–1.5 (for example 25/17 px).
- **Mobile display type shrinks to about 55–60 %** (56 → 32 px, 80 → 43 px, 44 → 24 px). It never stays at desktop size.
- **Few words above the fold.** The calmest pages show 48 and 61 words; busier ones show 93 and 106. Pages that feel calm stay under about 60.
- **Text measure:**
  - Copy columns: 640–720 px.
  - Content: 980–1024 px.
  - Wide layouts: 1200–1440 px.
- **Vertical rhythm is generous.** Section padding is 96–160 px on desktop (measured: 116, 120–160, 128) and about 64 px on mobile.
- **Shape families are small and consistent.**
  - Pill buttons are everywhere (radius 40 px up to 9999 px).
  - Large cards: 18–28 px.
  - Product UI controls: 4–8 px.
- **Elevation comes from surface color first.** The most refined pages use no shadows at all, apart from occasional cards (`0 4px 12px` at 8 % black). Others use soft, layered shadows or 1 px hairlines.
- **Navigation is light.** Either 44 px high, `rgba(255,255,255,.8)` with `saturate(1.8) blur(20px)`, fixed; or 54–76 px high and transparent over the hero.
- **Motion is short and eased.**
  - UI feedback: 100–160 ms.
  - State changes: 240–320 ms with curves such as `cubic-bezier(0.4, 0, 0.6, 1)`, `cubic-bezier(0.25, 1, 0.5, 1)`, and `cubic-bezier(0.4, 0, 0.2, 1)`.
  - Reveals: 600–800 ms with a strong ease-out such as `cubic-bezier(0.16, 1, 0.3, 1)`.
  - The best sites ship dozens of `prefers-reduced-motion` rules.
- **Neutrals are not pure.** Text is a near-black such as `#1d1d1f`, `#191919`, or `#242424`, or a deep navy. Secondary text is a grey at 56–72 % opacity.

## Starter tokens

Implement these as CSS custom properties (or the framework's theme equivalent) in one tokens file. Record any change and its reason in `docs/design-system.md`.

### Typography

```css
:root {
  --font-sans: "Segoe UI Variable Text", "Segoe UI", "Selawik", sans-serif;
  --font-display: "Segoe UI Variable Display", "Segoe UI", "Selawik", sans-serif;
  --font-mono: "Cascadia Mono", "Cascadia Code", ui-monospace, monospace;

  /* Showcase scale (fluid from 390 to 1440 px) */
  --text-display: clamp(2.75rem, 1.6rem + 4.7vw, 5rem);       /* 44 → 80 px */
  --text-headline: clamp(2rem, 1.45rem + 2.25vw, 3.5rem);     /* 32 → 56 px */
  --text-title: clamp(1.5rem, 1.2rem + 1.15vw, 2.25rem);       /* 24 → 36 px */
  --text-lead: clamp(1.1875rem, 1.05rem + 0.5vw, 1.5rem);     /* 19 → 24 px */
  --text-body: 1.0625rem;                                     /* 17 px */
  --text-small: 0.875rem;                                     /* 14 px */
  --text-caption: 0.75rem;                                    /* 12 px */

  /* Workspace scale (fixed, dense, Fluent-like) */
  --ui-title: 1.25rem;   /* 20 px, line-height 28 px */
  --ui-subtitle: 1rem;   /* 16 px, line-height 22 px */
  --ui-body: 0.875rem;   /* 14 px, line-height 20 px */
  --ui-meta: 0.8125rem;  /* 13 px, line-height 18 px */

  --leading-display: 1.05;
  --leading-headline: 1.1;
  --leading-title: 1.2;
  --leading-body: 1.47;

  /* Conservative because Selawik has no kerning; Segoe UI can take −0.03em at display size */
  --tracking-display: -0.02em;
  --tracking-headline: -0.012em;
  --tracking-body: 0;
  --tracking-caps: 0.06em;  /* only for short uppercase eyebrows */

  --weight-regular: 400;
  --weight-semilight: 350;
  --weight-semibold: 600;
}
```

Use `font-variant-numeric: tabular-nums` for every domain value, time, table column, and number that updates. Selawik ships Light, Semilight, Regular, Semibold, and Bold, so the weights above render the same family on every OS.

### Color

| Token | Value | Use | Contrast on white |
| --- | --- | --- | --- |
| `--ink` | `#14181F` | Primary text | 17.8:1 |
| `--ink-secondary` | `#5B6472` | Secondary text, two-tone headline continuation | 6.0:1 |
| `--ink-tertiary` | `#6B7380` | Meta text, captions | 4.8:1 |
| `--surface` | `#FFFFFF` | Default background | n/a |
| `--surface-soft` | `#F5F6F8` | Alternating sections, workspace canvas | n/a |
| `--surface-inverse` | `#0B0E13` | Dark showcase sections | n/a |
| `--line` | `#E3E6EA` | Hairline borders and dividers | n/a |
| `--azure` | `#0078D4` | Filled primary buttons, focus rings, selected states | 4.5:1 (white text on it) |
| `--azure-text` | `#0067B8` | Text links and Azure-blue text | 5.8:1 |
| `--azure-tint` | `#F3F8FD` | AI-output panel background | n/a |
| `--signature` | `#DA291C` (set from the hub profile) | Hub signature mark and one accent moment per page; never for errors | Check ≥ 4.5:1 |
| `--persp-a` | `#00695C` (set from the hub profile) | First perspective's indicator and header rule only | Check ≥ 4.5:1 |
| `--persp-a-tint` | `#EEF6F4` | First perspective's indicator background | n/a |
| `--persp-b` | `#5C2D91` (set from the hub profile) | Second perspective's indicator and header rule only | Check ≥ 4.5:1 |
| `--persp-b-tint` | `#F5F1FA` | Second perspective's indicator background | n/a |
| `--success` / `--warning` / `--danger` | Fluent semantic palette | Status, always with an icon or text | AA required |

Neutrals are tinted slightly cool toward Azure, the way strong brands tint their neutrals toward their brand color. In dark sections, invert to `--surface-inverse` with `#F5F6F8` text and `rgba(255,255,255,.64)` secondary text.

### Space, size, and layout

```css
:root {
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 24px; --space-6: 32px; --space-7: 48px; --space-8: 64px;
  --space-9: 96px; --space-10: 128px; --space-11: 160px;

  --section-pad: clamp(64px, 2.5rem + 6.5vw, 144px);  /* showcase vertical rhythm */
  --measure-text: 680px;      /* copy columns */
  --measure-content: 1024px;  /* standard content */
  --measure-wide: 1320px;     /* card rails, workspace */
  --gutter: clamp(20px, 4vw, 48px);
  --nav-height: 52px;
}
```

### Shape and elevation

```css
:root {
  --radius-control: 8px;   /* inputs, workspace buttons, chips */
  --radius-card: 16px;     /* workspace cards and panels */
  --radius-tile: 28px;     /* showcase tiles and media cards */
  --radius-pill: 999px;    /* showcase CTAs, language switcher, tags */

  --shadow-float: 0 2px 4px rgba(20, 24, 31, .06), 0 8px 24px rgba(20, 24, 31, .08);
  --shadow-overlay: 0 4px 8px rgba(20, 24, 31, .08), 0 24px 48px rgba(20, 24, 31, .14);
}
```

Use `--shadow-float` only for elements that float (menus, popovers, sticky panels), and `--shadow-overlay` only for dialogs. Cards rest on a contrasting surface or a 1 px `--line` border, never on a shadow.

### Motion

```css
:root {
  --duration-fast: 120ms;     /* hover, press, toggle */
  --duration-base: 240ms;     /* expand, switch tabs, panel slide */
  --duration-slow: 600ms;     /* section reveal, hero entrance */
  --ease-standard: cubic-bezier(0.4, 0, 0.2, 1);
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 1ms !important;
    transition-duration: 1ms !important;
    scroll-behavior: auto !important;
  }
}
```

A reveal moves at most 16–24 px and fades from 0 to 1 opacity. It runs once, when the element first enters the viewport.

### Component specs

| Component | Spec |
| --- | --- |
| Navigation | `--nav-height` tall, sticky, `rgba(255,255,255,.8)` background with `saturate(180%) blur(20px)`, 1 px `--line` bottom border once scrolled. Logo left, at most five links, language switcher and one pill CTA right. 14 px text. |
| Showcase button | Pill, 17 px regular text, padding 12 × 24 px, minimum height 44 px. Primary is filled `--azure`; secondary is a text link in `--azure-text` with a chevron (›). |
| Workspace button | `--radius-control`, 14 px semibold, height 32 px (compact) or 40 px (default). One filled primary per view; others are subtle (`--surface-soft`) or outline. |
| Eyebrow | 14–17 px semibold, `--azure-text` or `--signature`, sentence case, directly above a headline with 8–12 px space. |
| Tile | `--radius-tile`, `--surface-soft` or a soft tint, padding 40–56 px, headline top-left, media bleeding to the edge at the bottom or right. |
| Stat | Number at `--text-headline` semibold with tabular numerals, label at `--text-small` in `--ink-secondary` below. Three or four per row. |
| AI-output panel | `--azure-tint` background, 3 px `--azure` left rule, `--radius-card`. Header shows "AI draft" (localized), model or source chips, and a timestamp. Footer has Accept, Edit, and Reject actions. |
| Synthetic-data notice | Small, persistent pill in the nav or page footer: "Synthetic demo data" (localized) with an info icon. Calm, never alarming. |
| Language switcher | Pill segmented control with the language codes from the hub profile (for example DE · FR · IT · EN), current language in semibold. |
| Perspective indicator | Used when the use case has a single perspective. Pill in the header, left of the language switcher. It has a perspective tint background, a 16 px icon and a 14 px semibold label in the perspective accent: an icon that represents each perspective, with its localized label from the hub profile. A 3 px rule in the same accent runs along the header's bottom edge. At 390 px, keep the icon and a short label; never hide it. |
| Perspective switch | Shown only when the use case supports more than one perspective. Pill segmented control in the same header position, replacing the indicator; never show both. The selected segment uses the indicator styling (tint, icon, label, accent, and header rule), the other is neutral. At 390 px, both segments keep their icon and short label. Switching uses `--duration-base` and keeps scroll position, open case, and language. |

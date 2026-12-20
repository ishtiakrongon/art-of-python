# DESIGN_SYSTEM.md — Warm Editorial Engineering Press (v3 · Tailwind CSS v4 + OKLCH)

## 1. Visual Direction
*The Art of Python* v3 embodies a **Warm Editorial Engineering Press** aesthetic: quiet paper-and-ink reading clarity on long-form study pages, paired with **one signature architectural moment** on the homepage—the refined **interlocking diagonal-sliced bookshelf**.

- **Restraint principle:** Spend boldness in one place (the diagonal volume slices and their hover illumination); keep headers, sidebars, reading prose, callouts, and hubs serene, structured, and hairline-ruled.
- **Zero clutter:** No ALL-CAPS pill eyebrows above headings, no repeated `→` arrows on every link, no competing multi-CTA hero rows, and no generic marketing card grids.

## 2. Typography (Astro 7 Built-In Fonts API + Tailwind v4 `@theme inline`)
- **Display & Headings (`--font-display`):** `Plus Jakarta Sans Variable` (`700` / `800`, `-0.025em` tracking).
- **Body Prose (`--font-sans`):** `Inter Variable` (`16.5px` base, `1.7` line-height, weight `425` so Windows ClearType stays crisp; **`<strong>` at weight `720`**).
- **Code (`--font-mono`):** `JetBrains Mono Variable` (`14px`, weight `450`, `1.65` line-height, strictly `≤78` chars/line).
- **Measure & Numerals:** Strict **`66ch`** editorial prose measure on reading pages; `font-variant-numeric: tabular-nums` on chapter indices, tables, counters, and Big-O complexity grids.

## 3. Color System (OKLCH · 60–30–10 · Preserved 5-Color Identity)
Anchored to the owner's five signature hues—**Mint (`#22CA98`)**, **Slate Indigo (`#4E5166`)**, **Warm Coral (`#F48668`)**, **Lavender Mist (`#F8F1FF`)**, and **Sky Cerulean (`#54A9E0`)**—expressed as canonical **OKLCH** semantic tokens in [site/src/styles/tokens.css](../site/src/styles/tokens.css) and mapped into Tailwind v4 via `@theme inline` in [site/src/styles/app.css](../site/src/styles/app.css):

- **60% Neutral Canvas & Surfaces:**
  - Light default (`:root`): warm paper canvas (`--bg-canvas`), crisp white elevated plates (`--bg-surface`), restrained lavender-mist subtle tint (`--bg-subtle`).
  - Dark mode (`.dark`): deep slate-indigo charcoal derived from `#4E5166` (never pure `#000`/`#FFF`), stepped surface lightness + low-opacity white `1px` hairlines.
- **30% Structural Ink & Borders:** Deep slate-indigo primary ink (`≥ 12:1` on light paper, `≥ 13:1` in dark mode), calibrated muted ink (`≥ 6:1`), and WCAG 1.4.11-compliant `--border-strong` (`≥ 3:1`).
- **10% Accents & Semantic Status:** Sky Cerulean primary link/focus accent (darkened for light AA text), Mint for Track 0 / Easy / Checkpoints, Warm Coral for Book II / Medium / Warnings, Rose for Hard / Debugging alerts.
- **SVG Diagram Token Parity:** All 17 `--svg-*` tokens map directly onto the OKLCH light/dark palette so all 87 existing Book I & Book II diagrams adapt automatically in Light, Dark, and Print modes.

## 4. Icons, Layout & Motion
- **Single Icon Pack:** Static **Lucide** SVGs (`1.75px` stroke, `currentColor`) via [Icon.astro](../site/src/components/Icon.astro). Zero mixed Unicode dingbats.
- **Reading Shell (`BookLayout` / `FundamentalsLayout`):** 3-column desktop (`268px` sidebar · `66ch` center · `220px` sticky **TOC Scroll-Spy** rail), collapsing below `1240px` (Windows split-screen) to a single reading column + native `<dialog>` slide-over Chapters drawer.
- **Motion Tier:** Functional (`120–180ms` `ease-out`), native `<dialog>` `@starting-style` + `transition-behavior: allow-discrete` (with `data-closing` exit fallback), and zero-JS `@view-transition { navigation: auto; }` gated by `prefers-reduced-motion: no-preference`.

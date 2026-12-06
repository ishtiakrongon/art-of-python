# DESIGN_SYSTEM.md — Visual Identity, Color Palette & Motion Language (v2)

## 1. Visual Direction
*The Art of Python* pairs **editorial reading clarity** (inspired by Mintlify & Ghost's crisp scannability and bold typographic hierarchy) with a **distinctive geometric identity** on the homepage and warm, zero-strain reading ergonomics on chapter pages.

## 2. Typography (Astro 7 Built-In Fonts API)
- **Display & Headings (`--font-display`):** `Plus Jakarta Sans Variable` (`700` / `800` ExtraBold, `-0.025em` tight tracking) — bold, modern, geometric confidence.
- **Body Prose (`--font-body`):** `Inter Variable` (`16.5–17px`, weight `425–430` base so Windows ClearType never looks thin; **`<strong>` at weight `720`** with deeper ink contrast so key concepts pop!).
- **Code (`--font-mono`):** `JetBrains Mono Variable` (`14px`, weight `450`, `1.65` line-height, strictly `≤78` chars/line).

## 3. Color Palette (Light Mode Owner Spec + Harmonized Dark Mode)

### Light Mode (Anchored to Owner Palette)
| Role | Hex | Usage |
|---|---|---|
| **Primary Accent / Unlocked Mint** | `#22CA98` | Unlocked status badges, active highlights, emerald callouts, hover illumination edge |
| **Deep Slate Indigo (Ink & Dark Surface)** | `#4E5166` | Primary headings, strong UI text, locked card steel base, bold contrast elements (paired with `#1D2030` deep slate-ink for long-form WCAG AAA body readability) |
| **Warm Coral Accent** | `#F48668` | Accent highlights, interactive focus pops, Medium/Warning visual accents, diagonal hover energy |
| **Soft Lavender Mist** | `#F8F1FF` | Atmospheric surface tint, callout/panel backgrounds, subtle card elevation & hero glow |
| **Crisp Sky Cerulean** | `#54A9E0` | Primary links, navigation active states, info callouts, diagram primary connectors |
| **Page Canvas** | `#FDFCFF` / `#FFFFFF` | Clean bright editorial reading background with subtle `#F8F1FF` lavender warmth |

### Harmonized Dark Mode (Derived from `#4E5166` Slate Indigo)
| Role | Hex | Usage |
|---|---|---|
| **Deep Obsidian-Slate Canvas** | `#11131C` | Seamless next to VS Code Dark Modern in Windows split-screen |
| **Elevated Card / Surface** | `#1A1D2B` | Reading surfaces, cards, sidebar, code frame surround |
| **Subtle Slate Tint** | `#24283B` | Hover states, table headers, lavender-tinted `#231E33` soft accent panels |
| **Crisp Primary Ink** | `#ECEFF7` / `#FFFFFF` | High-contrast body & bold `<strong>` ink (WCAG AA/AAA verified) |
| **Luminous Accents** | `#2CE0AA` (Mint) · `#6BBDF2` (Sky) · `#FF967A` (Coral) · `#C9B8FF` (Soft Lavender) | Balanced for dark backgrounds without neon eye-strain |

> **Accessibility Rule:** Because `#22CA98`, `#F48668`, and `#54A9E0` are bright mid-tones, use darkened WCAG-AA ink variants (`#0F7A5B`, `#B84A2C`, `#1D6FA5`) when rendering small text on light backgrounds, while keeping the pure vibrant hexes for fills, borders, badges, diagonal slice accents, and dark-mode highlights!

## 4. Top Navbar & Homepage Hero (v2)
- **Navbar Links:** `Home` (`/`) · `Fundamentals 101` (`/fundamentals-101/`) · `Exercises` (`/exercises/`) · `Reference` (`/reference/`) + `Ctrl K` Search + Focus Mode + Theme Toggle.
- **Hero Header:** Bold editorial headline built around *"From Rookie Python Explorer to Mastering Python Backend Engineering"* with a concise, welcoming dialogue explaining the pure-reading + local VS Code workflow.
- **Diagonal / Triangle-Sliced Bookshelf Showcase (Locked Spec):**
  - **Geometry:** Paired interlocking diagonal split rows — 2 volumes per full-width band sliced diagonally down the middle (`clip-path: polygon(...)`):
    - **Row 1 (Unlocked):** **Fundamentals 101** (`#22CA98` mint identity) ⧸ **Book I: The Art of Python OOP** (`#54A9E0` sky cerulean identity).
    - **Row 2 (Locked — Coming Soon):** **Book II** ⧸ **Book III** (frosted `#4E5166` slate with crisp lock emblem).
    - **Row 3 (Locked — Coming Soon):** **Book IV** ⧸ **Book V** (frosted `#4E5166` slate with crisp lock emblem).
  - **Responsive Behavior:** Cleanly stacks to crisp 1-column cards on narrow screens (`< 720px`) while retaining its paired diagonal slash cleanly on `≥ 760px` (Windows split-screen & desktop!).
  - **"Light On / Light Off" Hover Motion:** Soft spotlight "lamp switch" glow — calm muted tint at rest; hovering an unlocked slice smoothly illuminates its surface + lights up a crisp colored diagonal accent edge (`#22CA98` / `#54A9E0`) with a subtle `2px` lift (`220ms cubic-bezier(0.22, 1, 0.36, 1)`); hovering a locked slice gives only a subtle cool rim shimmer + non-clickable `"Coming Soon"` cue (zero lift). Respects `@media (prefers-reduced-motion: reduce)`.
- **Reading Pages (Mintlify-Calm Unified Palette):**
  - Crisp bright paper (`#FDFCFF`) / deep obsidian-slate (`#11131C`) reading canvas, `#4E5166` slate headings (darkened `#1B1E2E` for body clarity), `#54A9E0` sky links (WCAG-AA `#1D6FA5` on light), `#22CA98` mint active tabs/checkpoints, `#F48668` coral warning/mistake accents, and subtle `#F8F1FF` lavender-tinted callout & sidebar surfaces.
- **Hubs (Static + Zero-Backend Client Polish):**
  - **Exercises Hub (`/exercises/`):** Instant client-side filter pills by Track (`All` / `Fundamentals 101` / `Book I`) and Difficulty (`All` / `Easy` / `Medium` / `Hard`) linking directly to every exercise & solution page.
  - **Reference Hub (`/reference/`):** Tabbed quick-lookup Python `3.14+` desk reference cards (Syntax & Types, f-strings & `pathlib`, Big-O Cheat Sheet, Windows `uv`/`pytest`/`ruff` Commands).

## 5. Exercise Difficulty Badges (`<DifficultyBadge />`)
Every exercise question displays a crisp pill badge immediately following the heading/question mark:
- **`Easy`**: Mint/Emerald soft tint + high-contrast emerald ink
- **`Medium`**: Warm Coral/Amber soft tint + high-contrast terracotta/amber ink
- **`Hard`**: Deep Rose/Indigo soft tint + high-contrast rose ink

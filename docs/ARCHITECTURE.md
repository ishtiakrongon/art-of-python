# ARCHITECTURE.md — *The Art of Python* Static Platform (Astro 7)

## 1. High-Level Architecture
*The Art of Python* is a 100% static website (`output: 'static'`) compiled by **Astro `7.4+`** (Rust compiler + Vite 8) into `site/dist/` and indexed at build time by **Pagefind**. It has zero server runtime, zero API routes, and zero database dependencies, making it portable across Vercel, Cloudflare Pages, or local `npm run preview`.

```text
art-of-python/
  AGENTS.md                  # Permanent root instructions for all agents
  docs/                      # Project Lead specs (this folder)
  references/                # Read-only reference TOC outlines (never copy PDFs)
  code/
    fundamentals-101/m01..m07/   # Verified Python 3.14+ refresher code & tests
    book-01/ch-01..ch-18/        # Book I verified code & tests (178 passing tests)
    book-02/ch-01..ch-16/        # Upcoming Book II verified code & tests
  scripts/
    verify.py                # Unified gate: <CodeFile> check + Ruff + Pyright + pytest
  site/
    src/
      components/            # CodeFile, Callout, Figure, Hint, DifficultyBadge, SidebarNav, diagrams/
      content/
        books/book-01/...    # Book I MDX manuscripts (72 pages + preface)
        fundamentals-101/... # Fundamentals 101 MDX manuscripts (7 modules × 3 tabs)
      data/                  # Centralized catalog metadata (books.ts, fundamentals.ts)
      layouts/               # BaseLayout.astro, BookLayout.astro
      pages/                 # /, /fundamentals-101/, /book-01/, /exercises/, /reference/
      styles/                # tokens.css, typography.css, layout.css, components.css, print.css
    dist/                    # Built static output + Pagefind index (gitignored)
```

## 2. Astro 7 Configuration Contracts
- **Built-in Fonts API (`astro.config.mjs`):** Uses `fontProviders.npm({ remote: false })` pointing to local `@fontsource-variable/plus-jakarta-sans` (`--font-jakarta`), `@fontsource-variable/inter` (`--font-inter`), and `@fontsource-variable/jetbrains-mono` (`--font-jbmono`), rendered via `<Font />` from `'astro:assets'` in `BaseLayout.astro`.
- **HTML Compression (`compressHTML: true`):** Explicitly set to preserve standard HTML whitespace between inline elements across all textbook pages (overriding Astro 7's `'jsx'` default).
- **Content Layer (`site/src/content.config.ts`):** Uses `glob()` loaders from `'astro/loaders'` and Zod 4 from `'astro/zod'`.
  - `books` collection: Books I–V (`preface`, `theory`, `project`, `exercises`, `solutions`).
  - `fundamentals` collection: Fundamentals 101 (`guide`, `exercises`, `solutions`).

## 3. Zero-Drift Code Import Pipeline (`CodeFile.astro`)
Manuscripts never duplicate long Python programs by hand. Instead, `<CodeFile src="book-01/ch-01/project/payroll.py" ins={[...]} />` reads the canonical `.py` file from `code/` at build time and renders it through **Expressive Code `0.44+`** (`github-light-default` / `tokyo-night`, synced via `data-code-theme`).
- `scripts/verify.py` parses every `<CodeFile src="..." />` across all MDX files to guarantee zero dangling imports before Ruff, Pyright, and pytest run.

## 4. Routing Map (v2)
| Route | Purpose |
|---|---|
| `/` | Hero & Full-Width Diagonal/Triangle-Sliced Series Bookshelf (Unlocked: Fundamentals 101 & Book I; Locked "Coming Soon": Books II–V) |
| `/fundamentals-101/` | Fundamentals 101 overview & 7-module index |
| `/fundamentals-101/module-0X/{,exercises/,solutions/}` | Concise Guide, Malik-style Exercises (with Easy/Medium/Hard badges), Separate Solutions |
| `/book-01/` | Book I overview & complete 18-chapter syllabus |
| `/book-01/preface/` | Local Windows + `uv` + Python 3.14 workshop setup |
| `/book-01/chapter-XX/{,project/,exercises/,solutions/}` | Theory & Diagrams, Guided Project, Exercises, Separate Solutions |
| `/exercises/` | Unified Exercises Hub across Fundamentals 101 & all published Books |
| `/reference/` | Fast Python 3.14+ Desk Reference (syntax, built-ins, Big-O, `uv`/`pytest` commands) |

## 5. Theme & Accessibility Architecture
- Uses modern CSS `color-scheme: light dark` + `light-dark()` + `<meta name="color-scheme">` override with a tiny inline FOUC-prevention script in `<head>` (graceful OS-theme fallback even with JS disabled).
- Split-screen (`<1240px`) navigation and `Ctrl+K` Pagefind search use native top-layer `<dialog>` elements (`Esc` and backdrop dismiss).
- Progressive hints use zero-JS native `<details>` / `<summary>`.

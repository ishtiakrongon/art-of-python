# AGENTS.md — Permanent Instructions for *The Art of Python*

## 1. Mission & Product Philosophy
**The Art of Python** is a pure-reading, visual, publication-grade static digital textbook library for Python backend engineers.
- **Content is the product.** No browser IDE, no in-browser code execution, no learner accounts, no backend server, no database, no gamification, no streak counters, and no analytics.
- **Workflow:** The reader studies on a **Windows split-screen** (browser on one half, VS Code + PowerShell + `uv` on the other) and writes/tests every script and project locally.
- **Role Hierarchy:** **Neonie** acts as Project Lead & Chief Architect. Sub-agents and `/teamwork` workers execute scoped, disjoint chapters/modules strictly following this file and `docs/*.md`.

## 2. Frontend Design Rules
  For all UI, styling, layout, or frontend work in this repository, read and
  follow `docs/modern-design-philosophy.md` first (including the Kickoff Gate
  and Pre-Ship Gate). Read `docs/design-decisions.md` first if it exists.

## 3. Locked Technology Stack
- **Site Engine:** **Astro `7.4+`** (`output: 'static'`, Rust compiler, Vite 8, `compressHTML: true`).
- **Fonts:** **Astro 7 Built-In Fonts API** (`fontProviders.npm({ remote: false })` in `astro.config.mjs`) with `<Font />` from `'astro:assets'`:
  - Display/Headings: `Plus Jakarta Sans Variable` (`--font-jakarta`, bold `700`/`800`)
  - Body Prose: `Inter Variable` (`--font-inter`, `425` base / `720` bold `<strong>`)
  - Code: `JetBrains Mono Variable` (`--font-jbmono`, `450` weight)
  - Never mix raw `@fontsource-variable/*` CSS imports with Astro Fonts.
- **Code Blocks:** `astro-expressive-code` (`0.44+`) configured in `ec.config.mjs`, imported directly from real `.py` files via `<CodeFile src="..." />` (zero copy-paste drift).
- **Search:** Build-time static **Pagefind** (`npx pagefind --site site/dist`).
- **Python Runtime & Quality:** **Python `3.14+`** managed with **`uv`**, **`ruff`** (strictly `line-length = 78` so code never horizontally scrolls in Windows split-screen!), **`pyright`** (`standard` mode, 0 errors), and **`pytest`**.

## 4. Reference Books & Copyright Policy (`references/`)
- The `references/` folder contains extracted Table-of-Contents outlines (`*-toc.md`) for curriculum architecture and exercise inspiration only.
- **NEVER read the PDFs** and **NEVER copy text, code, or diagrams** from copyrighted books. Write 100% original prose, original Python `3.14+` code, and original SVG diagrams.

## 4. Non-Negotiable Sub-Agent & Teamwork Rules
Read `docs/TEAMWORK_PLAYBOOK.md`, `docs/ARCHITECTURE.md`, `docs/STYLE_AND_PEDAGOGY.md`, `docs/DESIGN_SYSTEM.md`, and `docs/CURRICULUM_ROADMAP.md` before authoring.

1. **Disjoint Directory Ownership:** Chapter/module worker agents may ONLY write inside their assigned folders (`code/<track>/<unit>/`, `site/src/components/diagrams/<unit>/`, `site/src/content/<track>/<unit>/`). **NEVER** edit shared files (`site/src/data/*`, `pyproject.toml`, `package.json`, `astro.config.mjs`, `site/src/layouts/*`, `site/src/styles/*`) from parallel worker agents—only the Project Lead edits shared files.
2. **Preserve Completed Books:** Never alter verified Book I content (`code/book-01/`, `site/src/content/books/book-01/`, `site/src/components/diagrams/b01-c*`) unless explicitly instructed by the owner.
3. **Python Verification & Module Isolation:**
   - Every code file must pass `uv run ruff format --check`, `uv run ruff check` (`≤78` chars), and `uv run pyright`.
   - Intentional buggy debugging snippets live in `examples/errors/*.py` and MUST be verified via `pytest.raises(...)`.
   - Every test suite loads chapter/module files via `importlib.util.spec_from_file_location` with globally unique module names (`f101_mXX_*`, `b01_cXX_*`, `b02_cXX_*`) so `uv run pytest` across the entire repo has zero collisions.
   - Run final scripts live with `uv run python ...` so every terminal output quoted in MDX is exact and verified.
4. **Theme-Aware SVG Diagrams:**
   - Use ONLY `--svg-*` CSS tokens and `--font-display`/`--font-body`/`--font-mono` variables so every SVG adapts cleanly to Light, Dark, and Print modes.
   - Prefix every `<marker id>`, `<title id>`, and `<desc id>` uniquely with the unit + figure number (e.g. `arr-f02-1`).
   - Give generous horizontal width/padding inside every rounded box so monospace text never touches or clips borders.
5. **Exercise Difficulty Badges:**
   - Every exercise question MUST show a `<DifficultyBadge level="easy" | "medium" | "hard" />` right after the question heading/question mark, progressive `<Hint>` disclosures, and full annotated answers on a separate `solutions.mdx` page.

## 5. Mandatory Verification Gate
Before marking any milestone complete, ALL commands below must pass with exit code `0`:
```powershell
uv run python scripts/verify.py   # <CodeFile> imports + ruff + pyright + pytest
npm run build                     # astro check + astro build + pagefind
```

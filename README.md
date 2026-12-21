# The Art of Python

> **From Rookie Python Explorer to Mastering Python Backend Engineering**

A pure-reading, visual, publication-grade static digital textbook library built with **Astro `7.4+`**, **Tailwind CSS `4.3+`** (OKLCH semantic tokens), **Expressive Code `0.44+`**, **Pagefind**, theme-aware custom **SVGs**, and **Python `3.14+` + `uv`**.

No browser IDEs, no streak counters, no accounts, and no backend database. Designed for a **Windows split-screen study workflow**: read deep mental models, diagrams, and diff-highlighted milestones on one half of your monitor while writing and testing real Python locally in VS Code on the other.

---

## Library Status

| Track / Volume | Scope | Status |
|---|---|---|
| **Fundamentals 101** | 7 concise non-OOP Python `3.14+` modules · 42 tiered (`Easy` / `Medium` / `Hard`) exercises + separate solutions | **Unlocked & Live** |
| **Book I — The Art of Python OOP** | 18 full chapters + Preface · 47 custom SVG diagrams · 18 guided projects + *Hotel Housekeeping Task Manager* capstone | **Unlocked & Live** |
| **Book II — Object-Oriented System Design & Patterns** | 16 full chapters + Preface · 40 custom SVG diagrams · 16 guided projects (Sorting, Queue Simulation, Postfix, Dijkstra/MST, BSTs) + *Campus Library & Courier Logistics* capstone | **Unlocked & Live** |
| **Book III — Backend Engineering Fundamentals** | 15 full chapters + Preface · 32 custom SVG diagrams · 15 guided projects (System Design, HTTP/WSGI, REST/RFC 9457, Keyset Pagination, SQL/Indexes/ACID, Security, `asyncio`) + *Hotel Room Operations Backend Service* capstone | **Unlocked & Live** |
| **Book IV — The Art of FastAPI** | 16 chapters covering Pydantic v2, SQLAlchemy 2.x, Alembic, auth, Docker, and regression testing | *Coming Soon* |
| **Book V — Production Backend Architecture** | 15 chapters covering hexagonal boundaries, outbox, caching, queues, observability & SLOs, scaling | *Coming Soon* |

**Current Verified Build:** `228` static HTML pages (incl. custom `404`) · `119` theme-aware inline SVG diagrams · `458` Ruff-formatted Python `3.14+` files (`≤78` chars/line) · `467` verified `<CodeFile>` imports · `450` passing `pytest` tests · `29,642` Pagefind-indexed words across `227` indexed pages.

---

## Key Features

- **Warm Editorial Engineering Press (v3):** Built with **Tailwind CSS v4** and canonical **OKLCH** semantic tokens (Light-first warm paper default + Dark Mode toggle syncing Tailwind `.dark`, Expressive Code, and all `119` SVG diagrams FOUC-free), unified **Lucide** icons, and a refined diagonal-sliced bookshelf on the homepage.
- **Zero-Drift Code Listings (`<CodeFile />`):** Every code snippet is imported directly at build time from real, tested `.py` files checked by **Ruff**, **Pyright**, and **pytest**—zero copy-paste rot.
- **Picture-First Mental Models:** Original inline SVG diagrams built on semantic `--svg-*` CSS tokens that adapt cleanly to Light Mode, Dark Mode, and Print.
- **Split-Screen Reading Ergonomics:** Optimal `66ch` prose measure with `tabular-nums`, deterministic **Active TOC Scroll-Spy**, and native top-layer `<dialog>` drawers below `1240px`—with every Python line kept `≤78` characters beside VS Code.
- **Upgraded Exercises & Reference Hubs:** URL-synced `/exercises/` filters (Track, Difficulty, instant topic search & empty-state recovery) and keyboard-accessible ARIA tabs on `/reference/` with `hidden="until-found"` Ctrl+F support and one-click Copy buttons for Windows `uv`/`pytest`/`ruff` commands.
- **Offline-Capable Static Search (`Ctrl+K` or `/`):** Build-time Pagefind index in an OKLCH-styled native `<dialog>` with zero external services.

---

## Tech Stack

- **Web Platform:** Astro `7.4+` (`output: 'static'`, Rust compiler, Vite 8, Astro 7 Built-In Fonts API via `fontProviders.npm({ remote: false })`)
- **Styling & Icons:** Tailwind CSS `4.3+` (`@tailwindcss/vite`), OKLCH semantic design tokens, native CSS `@starting-style` dialogs & `@view-transition`, and unified static **Lucide** SVGs
- **Typography:** `Plus Jakarta Sans Variable` (bold display/UI), `Inter Variable` (screen-optimized body), `JetBrains Mono Variable` (code) — 100% locally bundled
- **Code Highlighting:** `astro-expressive-code` (`0.44+`) with `github-light-default` / `tokyo-night` themes and diff markers
- **Search:** `pagefind`
- **Python Toolchain:** Python `3.14+`, `uv`, `ruff`, `pyright`, `pytest`

---

## Local Development (Windows PowerShell)

**Prerequisites:** Node.js `>=22.23.4` (tested on `v24.10.0`), Python `3.14+`, and `uv`.

```powershell
# 1. Install dependencies
npm install
uv sync

# 2. Run the local reading site (live reload)
npm run dev

# 3. Build static site + generate Pagefind search index
npm run build

# 4. Serve the built static site locally (includes Ctrl+K / "/" Pagefind search)
npm run preview

# 5. Run full verification (CodeFile imports + Ruff + Pyright + pytest + Astro build)
npm run verify
```

---

## Live Deployment & Docker

- **Live Site (Microsoft Azure Container Apps — Japan East):** https://art-of-python.whitebush-a897d1b0.japaneast.azurecontainerapps.io
- **Docker Hub Image:** https://hub.docker.com/r/ishtiakrongon/art-of-python (`nginx:1.27-alpine`, ~`28 MB` compressed)

```powershell
# Build and run the production static container locally on http://localhost:8080/
docker compose up --build -d

# Check container health endpoint
curl http://localhost:8080/healthz

# Stop and remove the local container
docker compose down
```

---

## Project Layout

```text
art-of-python/
  AGENTS.md                  # Permanent engineering & authoring rules
  Dockerfile                 # Multi-stage build (node:24-slim -> nginx:1.27-alpine)
  nginx.conf.template        # Cloud-ready Nginx config (${PORT:-8080}, gzip, /healthz, /404.html)
  docker-compose.yml         # Local containerized preview on port 8080
  .dockerignore              # Lean Docker build context (keeps code/ for <CodeFile> imports)
  docs/                      # Architecture, Design System, Curriculum & Teamwork Playbook
  code/
    fundamentals-101/        # Verified Python 3.14+ examples, solutions & pytest suites (M01–M07)
    book-01/                 # Verified Python 3.14+ examples, guided projects & tests (Ch 01–18)
    book-02/                 # Verified Python 3.14+ patterns, algorithms, capstone & tests (Ch 01–16)
    book-03/                 # Verified Python 3.14+ HTTP/WSGI, REST, SQLite/SQL, security, async & capstone (Ch 01–15)
  scripts/
    verify.py                # Unified gate: <CodeFile> imports + Ruff + Pyright + pytest
  site/
    src/
      components/            # Icon (Lucide), CodeFile, Callout, Figure, Hint, DifficultyBadge, Sidebars, SVG diagrams
      content/
        fundamentals-101/    # 7 non-OOP refresher modules (Guide, Exercises, Solutions)
        books/book-01/       # Preface + 18 comprehensive chapters (Theory, Project, Exercises, Solutions)
        books/book-02/       # Preface + 16 design patterns & algorithms chapters (Theory, Project, Exercises, Solutions)
        books/book-03/       # Preface + 15 backend engineering, REST API & database chapters (Theory, Project, Exercises, Solutions)
      data/                  # Centralized catalog metadata (books.ts, fundamentals.ts)
      layouts/               # BaseLayout, BookLayout, FundamentalsLayout
      pages/                 # Diagonal-sliced Homepage, Fundamentals 101, Books I–III, Exercises, Reference & 404
      styles/                # Tailwind v4 app.css, OKLCH tokens.css, 66ch prose.css, print.css
    dist/                    # Static output + Pagefind index (gitignored; deployable to Vercel / Cloudflare Pages)
```

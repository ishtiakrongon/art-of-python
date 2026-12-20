# TASKS.md — Phased Delivery Tracker (*The Art of Python*)

## Completed Milestones
- [x] **Milestone 1 (Book I Foundation + All 18 Chapters):** 75 static pages, 47 theme-aware SVGs, 162 verified Python 3.14 files, 178 passing `pytest` tests, Pagefind search index, moved & Git-initialized at `d:\github-repos\art-of-python`.

---

## Active Roadmap (v2)

### Phase 1 — Astro 7.4.14 Upgrade & Built-In Fonts API
- [x] Upgrade `astro` (`^7.4.14`), `@astrojs/mdx` (`^8.1.6`), `astro-expressive-code` (`^0.44.4`), `@astrojs/check` (`^0.9.12`)
- [x] Configure Astro 7 `fontProviders.npm({ remote: false })` for `Plus Jakarta Sans`, `Inter`, and `JetBrains Mono`
- [x] Migrate `site/src/content.config.ts` to Zod 4 (`astro/zod`) and set `compressHTML: true`
- [x] Verify all 75 existing Book I pages + 178 `pytest` tests + Pagefind pass cleanly on Astro 7

### Phase 2 — Project Lead Governance Docs (`AGENTS.md` + `docs/`)
- [x] Write `AGENTS.md` (permanent rules for Neonie & sub-agents)
- [x] Write `docs/ARCHITECTURE.md`, `docs/DESIGN_SYSTEM.md`, `docs/STYLE_AND_PEDAGOGY.md`, `docs/CURRICULUM_ROADMAP.md`, `docs/TEAMWORK_PLAYBOOK.md`, `docs/TASKS.md`

### Phase 3 — Visual Redesign, New Navbar, Diagonal-Sliced Homepage & Hubs
- [x] Apply new Light palette (`#22CA98`, `#4E5166`, `#F48668`, `#F8F1FF`, `#54A9E0`) + harmonized Dark mode tokens
- [x] Build new Navbar (`Home`, `Fundamentals 101`, `Exercises`, `Reference`)
- [x] Build Hero (*"From Rookie Python Explorer to Mastering Python Backend Engineering"*) + Diagonal/Triangle-Sliced Bookshelf (Unlocked: Fundamentals 101 & Book I; Locked "Coming Soon": Books II–V) with minimal "light on/off" hover animation
- [x] Build `<DifficultyBadge level="easy" | "medium" | "hard" />` component
- [x] Build `/exercises/` Hub & `/reference/` Hub

### Phase 4 — Python Fundamentals 101 (7 Non-OOP Modules, Python 3.14+)
- [x] Add `fundamentals` collection in `site/src/content.config.ts` & routes `/fundamentals-101/...`
- [x] Author Modules M01–M07 (Guide + Malik-inspired Exercises with Easy/Medium/Hard badges + Separate Solutions + verified Python 3.14 code & pytest tests) via parallel waves
- [x] Extend `scripts/verify.py`, run full verification + Astro 7 build + Pagefind + live Visual QA

### Phase 5 — Book II (*Object-Oriented System Design, Pythonic Patterns & Algorithms*)
- [x] Wire Book II catalog metadata (`site/src/data/books.ts`), routes (`/book-02/`, `/book-02/preface/`, `/book-02/[chapter]/[...section]/`), Preface, `/exercises/` filter pill, and unlocked Warm Coral (`#F48668`) homepage slice
- [x] Author all 16 chapters (Parts I–IV) across 4 parallel waves: 65 MDX manuscripts, 40 theme-aware SVG diagrams, 141 verified Python `3.14+` files (including *Campus Library & Courier Logistics* capstone), and 132 new `pytest` tests
- [x] Run full verification (`scripts/verify.py` → `337` `<CodeFile>` refs, `325` Ruff-formatted files, `0` Pyright errors, `374` passing `pytest` tests), Astro 7 static build (`165` pages), Pagefind index (`21,004` words), and live Browser Visual QA audit (Light/Dark, desktop + `780×900` split-screen)

### Phase 6 — Book III (*Backend Engineering Fundamentals*)
- [x] Wire Book III catalog metadata (`site/src/data/books.ts`), Editorial Violet (`tone-violet`) homepage slice, `/book-03/` routes, Preface, and `/exercises/` filter pill (`56` total exercise sets)
- [x] Author all 15 chapters (Parts I–IV) across 4 parallel waves: 61 MDX manuscripts, 32 theme-aware SVG diagrams, 133 verified Python `3.14+` stdlib files (SQLite + PostgreSQL parity, WSGI, REST/RFC 9457, keyset pagination, idempotency, B-tree indexes, ACID/migrations, `scrypt`/HMAC auth, `asyncio`, and `ops_service/` capstone), and 76 new `pytest` tests
- [x] Run full verification (`scripts/verify.py` → `467` `<CodeFile>` refs, `458` Ruff-formatted files, `0` Pyright errors, `450` passing `pytest` tests), Astro 7 static build (`228` pages), Pagefind index (`227` pages / `29,642` words), and live Browser Visual QA

### Phase 7 — Book IV (*The Art of FastAPI*)
- [ ] Plan and author Book IV (16 chapters covering Pydantic v2, SQLAlchemy 2.x, Alembic, auth, Docker, and regression testing)

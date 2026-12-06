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
- [ ] Build Book II Chapter 1 reference slice → Owner review → Author Chapters 2–16 in parallel waves

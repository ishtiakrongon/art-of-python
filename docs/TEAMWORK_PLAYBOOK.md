# TEAMWORK_PLAYBOOK.md — Parallel Sub-Agent Execution Protocol

This playbook defines how **Project Lead Neonie** coordinates `/teamwork` and parallel `book-author` sub-agents so large multi-chapter authoring waves finish fast with **zero merge conflicts** and **zero quality regressions**.

## 1. Roles & Strict File Ownership

| Role | Owns (Write Access) | Forbidden to Edit |
|---|---|---|
| **Project Lead (Coordinator)** | `AGENTS.md`, `docs/*`, `package.json`, `pyproject.toml`, `astro.config.mjs`, `ec.config.mjs`, `scripts/*`, `site/src/data/*`, `site/src/layouts/*`, `site/src/styles/*`, `site/src/pages/*`, `site/src/components/*` (shared UI) | N/A |
| **Fundamentals Author Wave** | Assigned modules ONLY: `code/fundamentals-101/m0X/`, `site/src/content/fundamentals-101/module-0X/` | All shared files, all `book-01/` files, other modules |
| **Book Chapter Author Wave** | Assigned chapters ONLY: `code/book-02/ch-XX/`, `site/src/components/diagrams/b02-cXX/`, `site/src/content/books/book-02/chapter-XX/` | All shared files, all `book-01/` files, other chapters |
| **Visual QA Auditor (`browser`)** | Read-only live browser inspection + screenshots at `1440×900` and `780×900` (Light & Dark) | All repository files |

## 2. Standard Wave Workflow
1. **Coordinator prep:** Ensure `site/src/content.config.ts`, shared components (`DifficultyBadge`, `CodeFile`, `Hint`, `Figure`), and `scripts/verify.py` are ready BEFORE spawning parallel workers.
2. **Parallel fan-out:** Spawn 2–4 worker sub-agents on completely disjoint chapter/module ranges. Each worker:
   - Reads `AGENTS.md`, `docs/STYLE_AND_PEDAGOGY.md`, and an existing gold-standard chapter/module first.
   - Writes verified Python `3.14+` code (`≤78` chars/line) + isolated `importlib` pytest suite (`f101_mXX_*` / `b02_cXX_*`).
   - Runs `uv run ruff format`, `uv run ruff check`, `uv run pyright`, and `uv run pytest` on its own folder before reporting done.
   - Executes project/example scripts via `uv run python ...` to quote exact live outputs.
   - Audits every SVG diagram for unique IDs and generous text-box padding.
3. **Coordinator integration:** After all workers finish:
   - Flip published statuses in `site/src/data/*.ts`.
   - Run full repo-wide `uv run python scripts/verify.py` (all `<CodeFile>` imports + Ruff + Pyright + all pytest suites).
   - Run `npm run build` (`astro check` + `astro build` + `pagefind`).
   - Run live browser Visual QA (`1440px` + `780px` split-screen, Light & Dark modes, Search, Hover states).
   - Fix any visual/SVG spacing tweaks, rebuild, and commit cleanly to Git.

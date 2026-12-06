# STYLE_AND_PEDAGOGY.md — Editorial, Code & Visual Standards

## 1. Author Voice
Write like a seasoned senior engineer mentoring a motivated learner at a whiteboard—combining *Fluent Python*'s technical honesty, *Head First*'s story-driven tension, and *Crafting Interpreters*' visual clarity.
- Use **bold text** strategically so key mental models, invariants, and trade-offs jump off the screen when scanning.
- Explain *why* a construct exists, *how* Python executes it, *when NOT* to use it, and *how* it fails in real code.
- Never write filler, hype, or thin bullet-point stubs.

## 2. Two Content Tiers

### Tier 1 — Python Fundamentals 101 (Concise Refresher + Practice)
- **Audience:** Readers who want to quickly revise core non-OOP Python `3.14+` syntax and sharpen problem-solving before or alongside Book I.
- **Strict Boundary:** Zero OOP/class concepts (signpost OOP topics directly to Book I).
- **3-Tab Module Anatomy:**
  1. `index.mdx` (`section: "guide"`): Crisp, scannable concept guide with verified `<CodeFile>` examples, subtle gotchas, and a quick-reference summary table.
  2. `exercises.mdx` (`section: "exercises"`): 6 Malik-inspired exercises spanning **Tracing / Predict Output**, **Conceptual Check**, **Bug Hunt**, and **Programming Challenges** — **2 Easy, 2 Medium, 2 Hard**, every heading ending with `<DifficultyBadge level="..." />` and progressive `<Hint>` disclosures.
  3. `solutions.mdx` (`section: "solutions"`): Separate URL with complete verified Python `3.14+` solutions, sample assertions, and brief explanations.

### Tier 2 — Core Volumes (Books I–V: Comprehensive Textbooks)
- **4-Tab Chapter Anatomy:**
  1. `index.mdx` (`section: "theory"`): Opening engineering tension → deep theory → 2–4 original theme-aware SVG diagrams → *Under the Hood* callout → *Debugging Lab* (real Python `3.14` traceback) → *Engineering Judgment (When NOT to Use This)* → Mastery Check.
  2. `project.mdx` (`section: "project"`): Requirements table → local Windows PowerShell `uv` setup → 3–4 incremental diff-highlighted milestones (`<CodeFile ins={[...]} />`) → exact verified terminal outputs → `pytest` suite → Design Review & Independent Extension.
  3. `exercises.mdx` (`section: "exercises"`): 5–6 varied high-signal exercises with `<DifficultyBadge>` pills and progressive `<Hint>` disclosures.
  4. `solutions.mdx` (`section: "solutions"`): Separate annotated answers with trade-offs.

## 3. Python `3.14+` Code Rules
- Target **Python `3.14+`** exclusively (`pyproject.toml` pins `>=3.14`).
- Strictly **`≤78` characters per line** (enforced by Ruff) so code never scrolls sideways in Windows split-screen.
- Meaningful modern type annotations (`list[T]`, `dict[K, V]`, `T | None`, `Self`, `Protocol`, PEP 695 generics, `@override` at appropriate chapters). Always distinguish static hints from runtime validation.
- Keep teaching files self-contained (or proper relative-import packages for capstones) so `uv run pyright` passes with `0` errors across the entire repo.
- Use fictional data only (hotel, library, campus, whole-yen integers, `Decimal` from strings when introduced).

## 4. Visual Diagram Standard ("A Picture Is Worth a Thousand Words")
- Author original inline SVG Astro components under `site/src/components/diagrams/<unit>/`.
- Use **only** `--svg-*` CSS tokens and `--font-display`/`--font-body`/`--font-mono` so diagrams look native in Light, Dark, and Print modes.
- Every SVG must have `<title id="...">`, `<desc id="...">`, and uniquely prefixed `<marker id="...">` attributes.
- Ensure generous padding inside every rounded box (`viewBox` width `760–820`, monospace labels `10.5–12px`) so text never touches borders or arrows.

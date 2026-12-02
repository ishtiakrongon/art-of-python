# The Art of Python — Digital Engineering Textbook Library

A pure-reading, visual, publication-grade static textbook library built with **Astro 5**, **Expressive Code**, **Pagefind**, theme-aware custom **SVGs**, and **Python 3.14 + `uv`**.

Designed specifically for a **Windows split-screen study workflow**: read rich theory, diagrams, and diff-highlighted milestones in the browser on one half of your monitor while typing and testing real Python locally in VS Code on the other.

## Quick Commands (Windows PowerShell)

```powershell
# Start the local reading site (live reload)
npm run dev

# Build static site + generate Pagefind search index
npm run build

# Serve the built static site locally (includes full Pagefind search)
npm run preview

# Run full verification (CodeFile import check + Ruff + Pyright + pytest + Astro build)
npm run verify
```

## Project Layout

```text
art-of-python/
  code/book-01/ch-01/       # Real, tested Python 3.14 examples, project & pytest suite
  scripts/verify.py         # Unified verification script
  site/
    src/
      components/           # CodeFile, Callout, Figure, Hint, SidebarNav, SVG diagrams
      content/books/        # Portable MDX manuscripts (Preface + Chapters)
      data/books.ts         # Five-volume catalog & Book I 18-chapter syllabus
      layouts/              # BaseLayout (search/theme/focus) & BookLayout (split-screen drawers)
      pages/                # Bookshelf home, Book I overview, dynamic chapter routes
      styles/               # tokens, bold screen-first typography, layout, components, print
    dist/                   # Static HTML/CSS/SVG/Pagefind output (deployable to Vercel / Cloudflare Pages)
```

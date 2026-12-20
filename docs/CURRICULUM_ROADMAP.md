# CURRICULUM_ROADMAP.md — Series Syllabus (*The Art of Python*)

Curriculum architecture informed by our four read-only TOC outlines in `references/`:
- `python-crash-course-2e-toc.md` → **Fundamentals 101** progression
- `cpp-programming-7e-toc.md` → **Fundamentals 101** exercise rigor + **Book II** classic CS Algorithms projects
- `head-first-design-patterns-2e-toc.md` + `python-master-art-of-design-patterns-toc.md` → **Book II** story-driven OOP design & modern Pythonic `3.14+` patterns

---

## Track 0 — Python Fundamentals 101 *(Unlocked Next — Non-OOP, Python 3.14+)*
7 concise modules (3 tabs each: `Quick Guide`, `Exercises` with Easy/Medium/Hard badges, `Solutions`):
1. **M01 — Variables, Data Types, Strings & Math** (name binding, `int`/`float`/`str`/`bool`/`None`, f-strings, `//`/`%`, precedence, type hints)
2. **M02 — Control Flow & Loops** (`if`/`elif`/`else`, truthiness, `match`/`case`, `for`/`range`/`enumerate`, `while`, `break`/`continue`)
3. **M03 — Lists, Tuples, Slicing & Comprehensions** (indexing, slicing, `sort()` vs `sorted()`, tuple unpacking, list comprehensions, shallow copies)
4. **M04 — Dictionaries, Sets & Nested Data** (`.get()`, `.items()`, dict/set comprehensions, set operations, nested records)
5. **M05 — Functions, Scope, Modules & Recursion** (positional/keyword/defaults, `*args`/`**kwargs`, LEGB scope, imports, recursion vs iteration basics)
6. **M06 — Files (`pathlib`), JSON & Exceptions** (`pathlib.Path`, `with`, UTF-8 text & JSON, `try`/`except`/`else`/`finally`, `raise`, `assert`)
7. **M07 — Testing Basics (`pytest`) & Reading Tracebacks** (`test_*.py`, `pytest.raises`, `@pytest.mark.parametrize`, bottom-up traceback reading)

---

## Book I — *The Art of Python OOP* *(COMPLETE — 18 Chapters + Preface, Untouched)*
- **Preface:** Local Windows + `uv` + Python 3.14 Workshop
- **Part I (Ch 1–5):** Thinking in Objects; Classes/Instances & Lookup; Methods/Binding & Alternative Constructors; Encapsulation & Invariants; Names/References/Aliasing & Copying
- **Part II (Ch 6–10):** Relationships & Composition; Inheritance/`super()`/Substitutability; Multiple Inheritance/Mixins/MRO; Polymorphism & Duck Typing; ABCs/Protocols & Dependency Inversion
- **Part III (Ch 11–15):** Dataclasses & Value Objects; Python Data Model (Dunders); Generics & Modern Typing; Iterators/Generators/Context Managers; Descriptors & `__slots__`
- **Part IV (Ch 16–17):** ADTs & Linear Structures; Trees, Priority Heaps & Dependency Graphs
- **Part V (Ch 18):** Capstone — **Hotel Housekeeping Task Manager**

---

## Book II — *Object-Oriented System Design, Pythonic Patterns & Algorithms* *(COMPLETE — 16 Chapters + Preface)*
*16 Chapters weaving Head First storytelling, Packt Pythonic idioms, and D.S. Malik's classic CS Algorithms into every guided project:*

### Part I — System Modeling & Design Principles (Ch 1–4)
1. **B02-C01 — From Requirements to Use Cases** (*Room Service Ordering Spec*)
2. **B02-C02 — Domain Modeling, Entities, Value Objects & UML** (*Library Catalog Domain*)
3. **B02-C03 — GRASP & SOLID Principles in Python** (*Cinema Seat Reservation Refactor*)
4. **B02-C04 — Boundaries, Ports & Composition Root** (*Pluggable Notification Gateway*)

### Part II — Behavioral Patterns & Algorithmic Engines (Ch 5–9)
5. **B02-C05 — Strategy Pattern & Pluggable Sorting Engines** *(Malik Ch 18: Insertion, Merge Sort, Quick Sort & Python Timsort behind a `SortStrategy` Protocol + Big-O comparison!)*
6. **B02-C06 — Observer Pattern & Discrete-Event Queue Simulation** *(Malik Ch 17: Event-driven hotel check-in / service queue simulator emitting typed lifecycle events!)*
7. **B02-C07 — Command Pattern, Macro Undo & Postfix Evaluator** *(Malik Ch 17: Stack-based Postfix expression calculator + reversible macro commands!)*
8. **B02-C08 — State Pattern & Explicit State Machines** (*Equipment Rental & Booking Lifecycle*)
9. **B02-C09 — Template Method, Hooks & Binary Search Pipelines** *(Malik Ch 18: Reusable search/report pipeline with binary search & hooks!)*

### Part III — Creational, Structural & Graph/Tree Algorithms (Ch 10–14)
10. **B02-C10 — Factory Method, Abstract Factory & Builder (and Singleton Trade-offs)** (*Configurable Report & Document Builder*)
11. **B02-C11 — Decorator, Proxy & Chain of Responsibility** (*Python `@decorator` vs Object Decorator + Caching/Protection Proxy + Request Filter Chain*)
12. **B02-C12 — Adapter, Facade & Graph Shortest-Path Routing** *(Malik Ch 20: Weighted graph adapter + **Dijkstra's Shortest Path** & **Minimum Spanning Tree** delivery/campus router!)*
13. **B02-C13 — Iterator, Composite & Binary Search Tree Traversals** *(Malik Ch 19: Recursive & iterative BST traversals + Composite menu/organization trees!)*
14. **B02-C14 — Compound Patterns (MVC/MVP) & Anti-Patterns** (*Combining patterns cleanly + diagnosing over-engineering*)

### Part IV — Design Synthesis & Capstone (Ch 15–16)
15. **B02-C15 — Repositories, Unit of Work & Evolutionary Refactoring** (*Legacy Booking System Rescue*)
16. **B02-C16 — Book II Capstone: Library & Campus Logistics System** (*Synthesizing patterns, search/sort strategies, event simulation, shortest-path routing, ADRs & contract tests*)

---

## Book III — *Backend Engineering Fundamentals* *(COMPLETE — 15 Chapters + Preface)*
- **Part I — Modern System Design & Web Networking (Ch 1–3):** How Modern Backend Systems Work; HTTP From First Principles; WSGI, Routing & Middleware Architecture (`miniweb`)
- **Part II — REST API Design & Bulletproof Contracts (Ch 4–7):** Resource-Oriented REST API Design; Boundary Validation, RFC 9457 Errors & API Evolution; Pagination, Filtering, Sorting & Query Contracts; Idempotency Keys, Retries & Rate Limiting
- **Part III — Relational Database Design & SQL Mastery (Ch 8–11):** Relational Data Modeling, Normalization & Constraints; SQL Fluency (Joins, CTEs, Window Functions & N+1 Defense); B-Tree Indexing, Query Plans & Performance Tuning; ACID Transactions, Concurrency & Schema Migrations
- **Part IV — Security, Async I/O, Observability & Capstone (Ch 12–15):** Authentication, Authorization & Trust Boundaries (`scrypt`/HMAC/RBAC); Async I/O, Event Loops & Bounded Concurrency (`asyncio`); Caching, Observability, Configuration & Backend Testing; Book III Capstone — **Hotel Room Operations Backend Service (`ops_service/`)**

---

## Future Horizon (Locked — "Coming Soon")
- **Book IV:** *The Art of FastAPI* (16 Chapters — Pydantic v2, SQLAlchemy 2.x, Alembic, Auth, Docker, Testing)
- **Book V:** *Production Backend Architecture* (15 Chapters — Hexagonal, Outbox, Caching, Queues, Observability, Scaling)

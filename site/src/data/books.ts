export interface ChapterMeta {
  number: number;
  slug: string;
  id: string;
  title: string;
  part: string;
  project: string;
  status: 'published' | 'planned';
}

export interface BookMeta {
  id: string;
  roman: string;
  slug: string;
  title: string;
  subtitle: string;
  description: string;
  spineColor: string;
  status: 'live' | 'planned';
  chapterCount: number;
  capstone: string;
  chapters: ChapterMeta[];
}

export const BOOKS: BookMeta[] = [
  {
    id: 'book-01',
    roman: 'Book I',
    slug: 'book-01',
    title: 'The Art of Python OOP',
    subtitle: 'From Your First Class to Engineered Systems',
    description:
      'Master modern Python object-oriented engineering from first principles: memory models, encapsulation, protocols, dataclasses, dunders, descriptors, ADTs, and a full CLI capstone.',
    spineColor: 'linear-gradient(135deg, #1E3A5F 0%, #2563EB 100%)',
    status: 'live',
    chapterCount: 18,
    capstone: 'Hotel Housekeeping Task Manager',
    chapters: [
      {
        number: 1,
        slug: 'chapter-01',
        id: 'B01-C01',
        title: 'Thinking in Objects',
        part: 'Part I — Foundations of Objects',
        project: 'Employee Payroll Calculator',
        status: 'published',
      },
      {
        number: 2,
        slug: 'chapter-02',
        id: 'B01-C02',
        title: 'Classes, Instances & the Lookup Chain',
        part: 'Part I — Foundations of Objects',
        project: 'Student Gradebook & Transcript Manager',
        status: 'published',
      },
      {
        number: 3,
        slug: 'chapter-03',
        id: 'B01-C03',
        title: 'Methods, Binding & Alternative Constructors',
        part: 'Part I — Foundations of Objects',
        project: 'Library Membership Card System',
        status: 'published',
      },
      {
        number: 4,
        slug: 'chapter-04',
        id: 'B01-C04',
        title: 'Encapsulation, Properties & Protecting Invariants',
        part: 'Part I — Foundations of Objects',
        project: 'Whole-Yen Digital Wallet',
        status: 'published',
      },
      {
        number: 5,
        slug: 'chapter-05',
        id: 'B01-C05',
        title: 'Names, References, Aliasing & Copying',
        part: 'Part I — Foundations of Objects',
        project: 'Shopping Cart Snapshot & Diff Tool',
        status: 'published',
      },
      {
        number: 6,
        slug: 'chapter-06',
        id: 'B01-C06',
        title: 'Object Relationships & Composition',
        part: 'Part II — Collaborating Objects & Design Seams',
        project: 'Hotel Room Assignment Engine',
        status: 'published',
      },
      {
        number: 7,
        slug: 'chapter-07',
        id: 'B01-C07',
        title: 'Inheritance, super(), and Substitutability',
        part: 'Part II — Collaborating Objects & Design Seams',
        project: 'Multi-Policy Payroll Engine',
        status: 'published',
      },
      {
        number: 8,
        slug: 'chapter-08',
        id: 'B01-C08',
        title: 'Multiple Inheritance, Mixins & MRO',
        part: 'Part II — Collaborating Objects & Design Seams',
        project: 'Composable Notification Formatter',
        status: 'published',
      },
      {
        number: 9,
        slug: 'chapter-09',
        id: 'B01-C09',
        title: 'Polymorphism & Duck Typing',
        part: 'Part II — Collaborating Objects & Design Seams',
        project: 'Multi-Method Payment Simulator',
        status: 'published',
      },
      {
        number: 10,
        slug: 'chapter-10',
        id: 'B01-C10',
        title: 'ABCs, Protocols & Dependency Inversion',
        part: 'Part II — Collaborating Objects & Design Seams',
        project: 'Pluggable Storage Engine',
        status: 'published',
      },
      {
        number: 11,
        slug: 'chapter-11',
        id: 'B01-C11',
        title: 'Dataclasses & Value Objects',
        part: 'Part III — Modern Typed Python & The Data Model',
        project: 'Typed Product & Order Catalog',
        status: 'published',
      },
      {
        number: 12,
        slug: 'chapter-12',
        id: 'B01-C12',
        title: 'The Python Data Model (Dunders)',
        part: 'Part III — Modern Typed Python & The Data Model',
        project: 'Exact-Arithmetic Money Library',
        status: 'published',
      },
      {
        number: 13,
        slug: 'chapter-13',
        id: 'B01-C13',
        title: 'Generics & Modern Static Typing',
        part: 'Part III — Modern Typed Python & The Data Model',
        project: 'Typed Generic Repository Library',
        status: 'published',
      },
      {
        number: 14,
        slug: 'chapter-14',
        id: 'B01-C14',
        title: 'Iterators, Generators & Context Managers',
        part: 'Part III — Modern Typed Python & The Data Model',
        project: 'Streaming Inventory CSV Processor',
        status: 'published',
      },
      {
        number: 15,
        slug: 'chapter-15',
        id: 'B01-C15',
        title: 'Object Internals: Descriptors & __slots__',
        part: 'Part III — Modern Typed Python & The Data Model',
        project: 'Mini Declarative Validation Framework',
        status: 'published',
      },
      {
        number: 16,
        slug: 'chapter-16',
        id: 'B01-C16',
        title: 'ADTs & Linear Structures',
        part: 'Part IV — Objects as Data Structures',
        project: 'Command-History Undo/Redo Text Editor',
        status: 'published',
      },
      {
        number: 17,
        slug: 'chapter-17',
        id: 'B01-C17',
        title: 'Trees, Priority Heaps & Dependency Graphs',
        part: 'Part IV — Objects as Data Structures',
        project: 'Priority-Aware Task Dependency Scheduler',
        status: 'published',
      },
      {
        number: 18,
        slug: 'chapter-18',
        id: 'B01-C18',
        title: 'Architecting Maintainable Python Applications',
        part: 'Part V — Book I Capstone Synthesis',
        project: 'Hotel Housekeeping Task Manager (Capstone)',
        status: 'published',
      },
    ],
  },
  {
    id: 'book-02',
    roman: 'Book II',
    slug: 'book-02',
    title: 'Object-Oriented System Design & Patterns',
    subtitle: 'Story-Driven Architecture, Pythonic Patterns & Classic Algorithms',
    description:
      'Translate ambiguous requirements into clean domain models, GRASP & SOLID seams, Pythonic GoF patterns, and classic CS algorithms—sorting engines, queue simulations, postfix evaluators, BSTs, and Dijkstra routing.',
    spineColor: 'linear-gradient(135deg, #B84A2C 0%, #F48668 100%)',
    status: 'live',
    chapterCount: 16,
    capstone: 'Library & Campus Logistics System',
    chapters: [
      {
        number: 1,
        slug: 'chapter-01',
        id: 'B02-C01',
        title: 'From Requirements to Use Cases',
        part: 'Part I — System Modeling & Design Principles',
        project: 'Room Service Ordering Specification',
        status: 'published',
      },
      {
        number: 2,
        slug: 'chapter-02',
        id: 'B02-C02',
        title: 'Domain Modeling, Entities, Value Objects & UML',
        part: 'Part I — System Modeling & Design Principles',
        project: 'Library Catalog Domain Model',
        status: 'published',
      },
      {
        number: 3,
        slug: 'chapter-03',
        id: 'B02-C03',
        title: 'GRASP & SOLID Principles in Python',
        part: 'Part I — System Modeling & Design Principles',
        project: 'Cinema Seat Reservation Refactor',
        status: 'published',
      },
      {
        number: 4,
        slug: 'chapter-04',
        id: 'B02-C04',
        title: 'Boundaries, Ports & Composition Root',
        part: 'Part I — System Modeling & Design Principles',
        project: 'Pluggable Notification Gateway',
        status: 'published',
      },
      {
        number: 5,
        slug: 'chapter-05',
        id: 'B02-C05',
        title: 'Strategy Pattern & Pluggable Sorting Engines',
        part: 'Part II — Behavioral Patterns & Algorithmic Engines',
        project: 'Multi-Algorithm Sorting Benchmark Engine',
        status: 'published',
      },
      {
        number: 6,
        slug: 'chapter-06',
        id: 'B02-C06',
        title: 'Observer Pattern & Discrete-Event Queue Simulation',
        part: 'Part II — Behavioral Patterns & Algorithmic Engines',
        project: 'Hotel Check-In Queue Simulator',
        status: 'published',
      },
      {
        number: 7,
        slug: 'chapter-07',
        id: 'B02-C07',
        title: 'Command Pattern, Macro Undo & Postfix Evaluator',
        part: 'Part II — Behavioral Patterns & Algorithmic Engines',
        project: 'Undoable Postfix Expression Engine',
        status: 'published',
      },
      {
        number: 8,
        slug: 'chapter-08',
        id: 'B02-C08',
        title: 'State Pattern & Explicit State Machines',
        part: 'Part II — Behavioral Patterns & Algorithmic Engines',
        project: 'Equipment Rental Lifecycle Machine',
        status: 'published',
      },
      {
        number: 9,
        slug: 'chapter-09',
        id: 'B02-C09',
        title: 'Template Method, Hooks & Binary Search Pipelines',
        part: 'Part II — Behavioral Patterns & Algorithmic Engines',
        project: 'Catalog Binary-Search Pipeline',
        status: 'published',
      },
      {
        number: 10,
        slug: 'chapter-10',
        id: 'B02-C10',
        title: 'Factories, Builder & Singleton Trade-offs',
        part: 'Part III — Creational, Structural & Graph/Tree Algorithms',
        project: 'Configurable Report & Document Builder',
        status: 'published',
      },
      {
        number: 11,
        slug: 'chapter-11',
        id: 'B02-C11',
        title: 'Decorator, Proxy & Chain of Responsibility',
        part: 'Part III — Creational, Structural & Graph/Tree Algorithms',
        project: 'Caching Proxy & Request Filter Pipeline',
        status: 'published',
      },
      {
        number: 12,
        slug: 'chapter-12',
        id: 'B02-C12',
        title: 'Adapter, Facade & Graph Shortest-Path Routing',
        part: 'Part III — Creational, Structural & Graph/Tree Algorithms',
        project: 'Dijkstra & MST Campus Delivery Router',
        status: 'published',
      },
      {
        number: 13,
        slug: 'chapter-13',
        id: 'B02-C13',
        title: 'Iterator, Composite & Binary Search Tree Traversals',
        part: 'Part III — Creational, Structural & Graph/Tree Algorithms',
        project: 'Composite Org Tree & Iterative BST Index',
        status: 'published',
      },
      {
        number: 14,
        slug: 'chapter-14',
        id: 'B02-C14',
        title: 'Compound Patterns (MVC/MVP) & Anti-Patterns',
        part: 'Part III — Creational, Structural & Graph/Tree Algorithms',
        project: 'Decoupled Booking Console (MVP)',
        status: 'published',
      },
      {
        number: 15,
        slug: 'chapter-15',
        id: 'B02-C15',
        title: 'Repositories, Unit of Work & Evolutionary Refactoring',
        part: 'Part IV — Design Synthesis & Book II Capstone',
        project: 'Legacy Booking System Rescue',
        status: 'published',
      },
      {
        number: 16,
        slug: 'chapter-16',
        id: 'B02-C16',
        title: 'Book II Capstone: Library & Campus Logistics System',
        part: 'Part IV — Design Synthesis & Book II Capstone',
        project: 'Library & Campus Logistics System (Capstone)',
        status: 'published',
      },
    ],
  },
  {
    id: 'book-03',
    roman: 'Book III',
    slug: 'book-03',
    title: 'Backend Engineering Fundamentals',
    subtitle: 'Understanding the Web from the Inside',
    description:
      'Build real mastery of TCP/HTTP, REST contracts, relational modeling, SQL & indexing, ACID transactions, security trust boundaries, and async I/O.',
    spineColor: 'linear-gradient(135deg, #4C1D95 0%, #7C3AED 100%)',
    status: 'planned',
    chapterCount: 15,
    capstone: 'Room Operations Service Blueprint',
    chapters: [],
  },
  {
    id: 'book-04',
    roman: 'Book IV',
    slug: 'book-04',
    title: 'The Art of FastAPI',
    subtitle: 'From Your First Endpoint to Production',
    description:
      'Engineer typed FastAPI modular monoliths with Pydantic v2, SQLAlchemy 2.x, Alembic migrations, auth policies, async pools, Docker, and regression suites.',
    spineColor: 'linear-gradient(135deg, #92400E 0%, #D97706 100%)',
    status: 'planned',
    chapterCount: 16,
    capstone: 'Hotel Operations Management API',
    chapters: [],
  },
  {
    id: 'book-05',
    roman: 'Book V',
    slug: 'book-05',
    title: 'Production Backend Architecture',
    subtitle: 'Thinking Like a Software Architect',
    description:
      'Hexagonal boundaries, transactional outbox, caching, durable workers, resilience, observability & SLOs, profiling, scaling, and recovery drills.',
    spineColor: 'linear-gradient(135deg, #1E293B 0%, #475569 100%)',
    status: 'planned',
    chapterCount: 15,
    capstone: 'Production Architecture Review & Evolution',
    chapters: [],
  },
];

export function getBook(bookId: string): BookMeta {
  const book = BOOKS.find((b) => b.id === bookId);
  if (!book) throw new Error(`Unknown bookId: ${bookId}`);
  return book;
}

export function groupChaptersByPart(chapters: ChapterMeta[]): Map<string, ChapterMeta[]> {
  const map = new Map<string, ChapterMeta[]>();
  for (const ch of chapters) {
    const list = map.get(ch.part) ?? [];
    list.push(ch);
    map.set(ch.part, list);
  }
  return map;
}

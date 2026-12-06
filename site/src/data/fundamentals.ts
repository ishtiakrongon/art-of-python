export interface FundamentalModuleMeta {
  number: number;
  slug: string;
  id: string;
  title: string;
  summary: string;
  topics: string[];
  exerciseCounts: { easy: number; medium: number; hard: number };
  status: 'published' | 'planned';
}

export const FUNDAMENTALS_MODULES: FundamentalModuleMeta[] = [
  {
    number: 1,
    slug: 'module-01',
    id: 'F101-M01',
    title: 'Variables, Types, Strings & Math',
    summary:
      'Name binding, built-in scalar types, f-string formatting, exact integer division, operator precedence, and starter type hints.',
    topics: ['int / float / str / bool / None', 'f-strings', '// and %', 'Precedence'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 2,
    slug: 'module-02',
    id: 'F101-M02',
    title: 'Control Flow & Loops',
    summary:
      'Boolean logic, truthiness traps, if/elif/else, structural match/case, for/range/enumerate, while loops, and break/continue guards.',
    topics: ['if / elif / else', 'match / case', 'for & enumerate', 'while guards'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 3,
    slug: 'module-03',
    id: 'F101-M03',
    title: 'Lists, Tuples, Slicing & Comprehensions',
    summary:
      'Zero-based & negative indexing, slicing step rules, in-place sort() vs sorted(), tuple unpacking, list comprehensions, and safe copying.',
    topics: ['Slicing', 'sort() vs sorted()', 'Tuple unpacking', 'Comprehensions'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 4,
    slug: 'module-04',
    id: 'F101-M04',
    title: 'Dictionaries, Sets & Nested Data',
    summary:
      'Fast hash-map lookups with .get(), iterating .items(), dict & set comprehensions, set algebra (|, &, -), and nested records.',
    topics: ['dict.get()', '.items()', 'Set algebra', 'Nested dicts/lists'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 5,
    slug: 'module-05',
    id: 'F101-M05',
    title: 'Functions, Scope, Modules & Recursion',
    summary:
      'Positional & keyword arguments, defaults, *args/**kwargs, LEGB scope, clean module imports, and recursion vs iteration basics.',
    topics: ['Parameters & defaults', '*args / **kwargs', 'LEGB scope', 'Recursion'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 6,
    slug: 'module-06',
    id: 'F101-M06',
    title: 'Files (pathlib), JSON & Exceptions',
    summary:
      'Cross-platform file I/O with pathlib.Path and with-blocks, UTF-8 JSON round-trips, try/except/else/finally, raising ValueError, and assert.',
    topics: ['pathlib.Path', 'JSON load/dump', 'try / except / finally', 'assert'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
  {
    number: 7,
    slug: 'module-07',
    id: 'F101-M07',
    title: 'Testing Basics (pytest) & Tracebacks',
    summary:
      'Writing focused test_*.py functions, pytest.raises, @pytest.mark.parametrize, and diagnosing Python 3.14 tracebacks bottom-up.',
    topics: ['pytest basics', 'pytest.raises', 'parametrize', 'Traceback reading'],
    exerciseCounts: { easy: 2, medium: 2, hard: 2 },
    status: 'published',
  },
];

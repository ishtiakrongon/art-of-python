import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const books = defineCollection({
  loader: glob({
    pattern: '**/*.mdx',
    base: './site/src/content/books',
  }),
  schema: z.object({
    title: z.string(),
    subtitle: z.string().optional(),
    bookId: z.string(),
    chapterId: z.string().optional(),
    chapterNumber: z.number().optional(),
    part: z.string().optional(),
    section: z.enum(['preface', 'theory', 'project', 'exercises', 'solutions']),
    readingTime: z.string().optional(),
    pythonVersion: z.string().default('Python 3.14'),
    description: z.string(),
  }),
});

const fundamentals = defineCollection({
  loader: glob({
    pattern: '**/*.mdx',
    base: './site/src/content/fundamentals-101',
  }),
  schema: z.object({
    title: z.string(),
    subtitle: z.string().optional(),
    moduleId: z.string(),
    moduleNumber: z.number(),
    section: z.enum(['guide', 'exercises', 'solutions']),
    readingTime: z.string().optional(),
    pythonVersion: z.string().default('Python 3.14+'),
    description: z.string(),
  }),
});

export const collections = { books, fundamentals };

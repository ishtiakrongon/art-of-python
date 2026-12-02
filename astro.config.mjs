import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import expressiveCode from 'astro-expressive-code';

export default defineConfig({
  srcDir: './site/src',
  publicDir: './site/public',
  outDir: './site/dist',
  trailingSlash: 'ignore',
  integrations: [expressiveCode(), mdx()],
  markdown: {
    syntaxHighlight: false,
  },
});

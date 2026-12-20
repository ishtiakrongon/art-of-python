import { defineConfig, fontProviders } from 'astro/config';
import mdx from '@astrojs/mdx';
import expressiveCode from 'astro-expressive-code';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  srcDir: './site/src',
  publicDir: './site/public',
  outDir: './site/dist',
  trailingSlash: 'ignore',
  compressHTML: true,
  integrations: [expressiveCode(), mdx()],
  vite: {
    plugins: [tailwindcss()],
  },
  markdown: {
    syntaxHighlight: false,
  },
  fonts: [
    {
      name: 'Plus Jakarta Sans Variable',
      cssVariable: '--font-jakarta',
      provider: fontProviders.npm({ remote: false }),
      weights: ['500 800'],
      styles: ['normal'],
      fallbacks: ['system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      options: { package: '@fontsource-variable/plus-jakarta-sans' },
    },
    {
      name: 'Inter Variable',
      cssVariable: '--font-inter',
      provider: fontProviders.npm({ remote: false }),
      weights: ['400 800'],
      styles: ['normal'],
      fallbacks: ['system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      options: { package: '@fontsource-variable/inter' },
    },
    {
      name: 'JetBrains Mono Variable',
      cssVariable: '--font-jbmono',
      provider: fontProviders.npm({ remote: false }),
      weights: ['400 700'],
      styles: ['normal'],
      fallbacks: ['ui-monospace', 'Cascadia Code', 'Consolas', 'monospace'],
      options: { package: '@fontsource-variable/jetbrains-mono' },
    },
  ],
});

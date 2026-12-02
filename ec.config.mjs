import { defineEcConfig } from 'astro-expressive-code';

export default defineEcConfig({
  themes: ['github-light-default', 'tokyo-night'],
  themeCssSelector: (theme) => `[data-code-theme='${theme.type}']`,
  defaultProps: {
    wrap: false,
    preserveIndent: true,
  },
  styleOverrides: {
    borderRadius: '10px',
    borderWidth: '1px',
    codeFontFamily: "'JetBrains Mono Variable', ui-monospace, Consolas, monospace",
    codeFontSize: '0.875rem',
    codeLineHeight: '1.65',
    codeFontWeight: '450',
    codePaddingBlock: '1rem',
    codePaddingInline: '1.15rem',
    uiFontFamily: "'Inter Variable', system-ui, sans-serif",
    uiFontSize: '0.8125rem',
    frames: {
      shadowColor: 'transparent',
      frameBoxShadowCssValue: 'none',
    },
  },
});

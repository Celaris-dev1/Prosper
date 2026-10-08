import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

// Fonts are variable and downloaded once into public/fonts/ (Google Fonts, latin subset).
// See README.md for how they were fetched.

// Headlines: Newsreader italic, variable 200-800 (400/500 used).
export const serif = "'Newsreader', Georgia, serif";
loadFont({
  family: 'Newsreader',
  url: staticFile('fonts/newsreader-italic.woff2'),
  style: 'italic',
  weight: '200 800',
  display: 'block',
});

// UI text: Zalando Sans, variable (300-600 used).
export const sans = "'Zalando Sans', system-ui, sans-serif";
loadFont({
  family: 'Zalando Sans',
  url: staticFile('fonts/zalando-sans.woff2'),
  style: 'normal',
  weight: '300 600',
  display: 'block',
});

// Logs and code: Geist Mono (400/500 used).
export const mono = "'Geist Mono', ui-monospace, monospace";
loadFont({
  family: 'Geist Mono',
  url: staticFile('fonts/geist-mono.woff2'),
  style: 'normal',
  weight: '400 500',
  display: 'block',
});

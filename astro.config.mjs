import { defineConfig } from 'astro/config';

// The public URL of the deployed page. Canonical and og:image URLs are built from it,
// so set SITE_URL in the host's build settings (or edit the fallback) to your real domain.
const site = process.env.SITE_URL || 'https://versalo-landing-x0vp.netlify.app';

export default defineConfig({
  site,
  build: {
    // Inline the CSS so the first paint needs no extra request (mobile PageSpeed).
    inlineStylesheets: 'always',
  },
});

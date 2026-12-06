# Versalo landing page

One-page landing page for Versalo (fictional), built with Astro. The output is static: the page sends no JS bundle and no web fonts, the CSS is inlined and the image is under 40 KB.

## Run locally

    npm install
    npm run dev        # http://localhost:4321
    npm run build      # static output in dist/

## Deploy

Live: https://versalo-landing-x0vp.netlify.app (PageSpeed mobile: 100 / 100 / 100 / 100)

Set `SITE_URL` to the public URL, e.g. `https://versalo-landing-x0vp.netlify.app`. The canonical link, `og:url` and `og:image` are built from it at build time (see `astro.config.mjs`). Netlify picks up its build settings from `netlify.toml`.

## Where the requirements live

| Requirement | Where |
|---|---|
| Headline, 3 benefits, pricing card | `src/pages/index.astro` (markup) |
| Form validation, success without reload | inline script at the bottom of `index.astro` |
| `generate_lead` dataLayer event | same script; fires only after a valid submit, once |
| title, description, OG, canonical | `<head>` of `index.astro` |
| OG image 1200×630 | `public/og.png` |

## How I verified it

`tests/verify.py` (Playwright) runs at a 390 px mobile viewport and checks:
- the headline text matches exactly, there are 3 benefit blocks, and the pricing card reads Starter $19/month
- `scrollWidth` ≤ 390 and no element extends past the viewport
- an empty submit shows both errors and pushes nothing to the dataLayer
- invalid emails (`abc`, `a@b`, `a b@c.com`, `@x.com`) and a whitespace-only name each show an error only on the wrong field
- a valid submit shows the success message with no navigation, and `window.dataLayer` then equals exactly `[{event:"generate_lead", plan:"starter"}]`
- all head tags are present

    pip install playwright && playwright install chromium
    python tests/verify.py                          # checks the live site
    python tests/verify.py http://localhost:4321/   # checks a local `npm run dev` / `npm run preview`

Each check prints PASS or FAIL, and the run ends with `FAILURES: []` when everything passes (exit code 0).
Screenshots are saved as mobile.png and errors.png in the current folder.

Lighthouse mobile (local) scored Performance 100, Accessibility 100, Best Practices 100 and SEO 100.

Problems the checks caught in the first AI draft, now fixed:
1. The pricing heading used `text-transform: uppercase`, so `innerText` read "STARTER". An automated check looking for "Starter" would have failed.
2. The orange accent text did not meet WCAG contrast on the cream background (Lighthouse a11y 95). Text now uses a darker shade.

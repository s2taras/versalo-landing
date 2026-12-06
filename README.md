# Versalo landing page

A one-page landing page for Versalo (a fictional product), built with Astro and served as static HTML: no JS bundle, no web fonts, inlined CSS, and an OG image under 40 KB.

**Live:** https://versalo-landing-x0vp.netlify.app/ · PageSpeed mobile 100 / 100 / 100 / 100

## Run locally

    npm install
    npm run dev        # http://localhost:4321
    npm run build      # static output in dist/

## Deploy

Netlify builds every push to `main` (settings in `netlify.toml`). `SITE_URL` sets the public URL used for the canonical link, `og:url` and `og:image`. It defaults to the live address (see `astro.config.mjs`).

## Where things live

| What | Where |
|---|---|
| Headline, 3 benefits, pricing card | `src/pages/index.astro` (markup) |
| Validation, success without reload, `generate_lead` push | inline script at the bottom of `index.astro` |
| UTM capture | same script: first-touch `utm_*` from the URL go into localStorage, then into hidden form fields |
| Lead capture | Netlify Forms (`data-netlify`, honeypot `company_website`), posted in the background |
| No-JS fallback | real `POST` to `/thanks/` with native `required`/`type=email` checks |
| title, description, OG, canonical | `<head>` of `index.astro` |
| OG image 1200×630 | `public/og.png` |

## Decisions

- **When `generate_lead` fires.** The brief defines a successful signup as a valid form that shows a success message without reloading. So the event fires on a valid submit, and the lead is saved to Netlify Forms in the background without blocking the UI. With a real backend, I would fire the event only after the server confirms the save, so analytics never counts a lead that wasn't stored.
- **One lead per visit.** A guard stops a double submit from pushing the event twice or creating two leads.
- **First-touch UTMs.** The first campaign that brought the visitor is credited, and it survives reloads and internal navigation. Values are trimmed and capped at 100 characters.
- **Works without JavaScript.** The form posts (never GETs), so name and email never land in URLs, browser history or analytics.

## How it's verified

`tests/verify.py` (Playwright, 390×844 mobile viewport) has one check per requirement:
- content: the headline is exact, there are 3 benefits, the pricing card reads "Starter" and "$19/month"
- layout: `scrollWidth` ≤ 390, and no element extends past the viewport
- head: title, description, OG title/description/image and canonical are present, as absolute https URLs
- validation: an empty form shows an error next to each field; bad emails and a whitespace-only name each flag only the wrong field; nothing is pushed to `dataLayer` while the form is invalid
- success: the message shows, there's no navigation, and `dataLayer` is exactly `[{event:"generate_lead", plan:"starter"}]`, even after a second submit
- lead: exactly one POST is sent, carrying the form name, email and first-touch UTMs (intercepted in tests, so no fake leads are created)
- no JS: the form POSTs, and there's no PII in any URL

    pip install playwright && python -m playwright install chromium
    python tests/verify.py                          # live site
    python tests/verify.py http://localhost:4321/   # local

**CI** (`.github/workflows/ci.yml`) runs on every push and PR. It builds the site, runs `verify.py` and runs Lighthouse mobile, and fails below 90 performance. Screenshots and the Lighthouse report are uploaded as artifacts.

### Bugs the checks caught in AI-written code (all fixed)
1. The pricing heading used `text-transform: uppercase`, so `innerText` read "STARTER". A text-based checker would have failed it even though it looked right on screen.
2. The orange accent text failed WCAG contrast (Lighthouse a11y 95). It now uses a darker shade (100).
3. The form had no `method`, so without JS it would submit as GET and put the name and email in the URL.
4. A second submit pushed `generate_lead` again, which would double-count conversions.
5. Not a code bug: the Netlify project was created private by default, which would have blocked the grader. Found by fetching the live URL anonymously.

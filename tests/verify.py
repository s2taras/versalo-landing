"""Checks every requirement of the Versalo brief against a running page.

Usage:
    python tests/verify.py                         # live site
    python tests/verify.py http://localhost:4321/  # local dev / preview

Exit code 0 when every check passes, 1 otherwise.
"""
import json
import os
import sys
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'https://versalo-landing-x0vp.netlify.app/'
CHROME = os.environ.get('CHROME_PATH')  # optional: use an installed Chrome instead of Playwright's
fails = []


def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond:
        fails.append(msg)


def mobile(browser, **extra):
    return browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3,
                               is_mobile=True, has_touch=True, **extra)


with sync_playwright() as p:
    browser = p.chromium.launch(**({'executable_path': CHROME} if CHROME else {}))

    # ---------- content, layout, head ----------
    ctx = mobile(browser)
    pg = ctx.new_page()
    pg.goto(URL)
    check(pg.locator('h1').inner_text() == 'Sell in 30 languages by Friday', 'headline is exact')
    check(pg.locator('.card').count() == 3, 'three benefit blocks')
    price = pg.inner_text('.price-card')
    check('Starter' in price and '$19/month' in price, 'pricing card reads "Starter" and "$19/month"')
    sw = pg.evaluate('document.documentElement.scrollWidth')
    check(sw <= 390, f'no horizontal scroll at 390px (scrollWidth={sw})')
    wide = pg.evaluate('[...document.querySelectorAll("body *")].filter(e => e.getBoundingClientRect().right > 390.5).map(e => e.tagName + "." + e.className)')
    check(not wide, f'no element extends past 390px {wide}')
    head = pg.evaluate('''() => ({
        title: document.title,
        description: document.querySelector('meta[name=description]')?.content,
        og_title: document.querySelector('meta[property="og:title"]')?.content,
        og_description: document.querySelector('meta[property="og:description"]')?.content,
        og_image: document.querySelector('meta[property="og:image"]')?.content,
        canonical: document.querySelector('link[rel=canonical]')?.href })''')
    check(all(head.values()), f'title, description, OG title/description/image, canonical present {head}')
    check(head['og_image'].startswith('https://') and head['canonical'].startswith('https://'), 'canonical and og:image are absolute https URLs')
    if urlparse(URL).hostname not in ('localhost', '127.0.0.1'):
        host = urlparse(URL).hostname
        check(urlparse(head['canonical']).hostname == host, f'canonical points at this site ({host}), not another domain')
        og_status = ctx.request.get(head['og_image']).status
        check(og_status == 200, f'og:image actually loads (HTTP {og_status})')
    check(pg.evaluate('document.getElementById("signup-form").method') == 'post', 'form method is POST (no PII in URLs if JS fails)')
    pg.screenshot(path='mobile.png', full_page=True)

    # ---------- validation ----------
    pg.click('button[type=submit]')
    check(pg.inner_text('#name-error') != '' and pg.inner_text('#email-error') != '', 'empty form shows an error next to each field')
    check(pg.evaluate('window.dataLayer.length') == 0, 'no dataLayer push on an invalid form')
    pg.fill('#name', 'Taras')
    for bad in ['abc', 'a@b', 'a b@c.com', '@x.com']:
        pg.fill('#email', bad)
        pg.click('button[type=submit]')
        check(pg.inner_text('#email-error') != '' and pg.inner_text('#name-error') == '', f'invalid email "{bad}" -> error on email only')
    pg.fill('#name', '   ')
    pg.fill('#email', 't@shop.com')
    pg.click('button[type=submit]')
    check(pg.inner_text('#name-error') != '' and pg.inner_text('#email-error') == '', 'whitespace-only name -> error on name only')
    pg.screenshot(path='errors.png', clip={'x': 0, 'y': pg.locator('#signup-form').bounding_box()['y'], 'width': 390, 'height': 420})
    check(pg.evaluate('window.dataLayer.length') == 0, 'still no dataLayer push after invalid attempts')
    pg.fill('#name', 'Taras')
    check(pg.inner_text('#name-error') == '', 'an error clears as soon as the field is fixed')
    ctx.close()

    # ---------- success, dataLayer, UTM attribution, lead payload ----------
    ctx = mobile(browser)
    pg = ctx.new_page()
    posts = []

    def capture(route):
        posts.append(route.request.post_data or '')
        route.fulfill(status=200, body='ok')  # don't create real leads while testing

    pg.route(lambda u: urlparse(u).path == '/', lambda route: capture(route) if route.request.method == 'POST' else route.continue_())
    sep = '&' if '?' in URL else '?'
    pg.goto(URL + sep + 'utm_source=newsletter&utm_medium=email&utm_campaign=launch')
    pg.goto(URL + sep + 'utm_source=other')  # first touch must win
    hidden = pg.evaluate('Object.fromEntries(["utm_source","utm_medium","utm_campaign"].map(k => [k, document.forms.signup.elements[k].value]))')
    check(hidden == {'utm_source': 'newsletter', 'utm_medium': 'email', 'utm_campaign': 'launch'}, f'first-touch UTMs fill the hidden fields {hidden}')
    navs = []
    pg.on('framenavigated', lambda f: navs.append(f.url))
    pg.fill('#name', 'Taras')
    pg.fill('#email', 'taras@shop.com')
    pg.click('button[type=submit]')
    check(pg.is_visible('#signup-success') and 'Taras' in pg.inner_text('#signup-success'), 'valid form shows the success message')
    check(pg.evaluate('document.activeElement.id') == 'signup-success', 'focus moves to the success message')
    check(not navs, 'no page reload on success')
    pg.evaluate('document.forms.signup.requestSubmit()')  # try a second submit
    dl = pg.evaluate('window.dataLayer')
    check(dl == [{'event': 'generate_lead', 'plan': 'starter'}], f'dataLayer is exactly one generate_lead/starter push {dl}')
    pg.wait_for_timeout(300)
    lead = {k: v[0] for k, v in parse_qs(posts[0]).items()} if posts else {}
    check(len(posts) == 1, f'exactly one lead POST sent ({len(posts)})')
    check(lead.get('form-name') == 'signup' and lead.get('email') == 'taras@shop.com' and lead.get('utm_source') == 'newsletter',
          f'lead POST carries the form name, email and UTMs {json.dumps(lead)}')
    ctx.close()

    # ---------- no JavaScript ----------
    ctx = mobile(browser, java_script_enabled=False)
    pg = ctx.new_page()
    pg.goto(URL)
    reqs = []
    pg.on('request', lambda r: reqs.append((r.method, r.url)) if r.is_navigation_request() else None)
    pg.route('**/thanks/', lambda route: route.fulfill(status=200, body='thanks') if route.request.method == 'POST' else route.continue_())
    pg.fill('#name', 'Taras')
    pg.fill('#email', 'taras@shop.com')
    pg.click('button[type=submit]')
    pg.wait_for_timeout(500)
    check(any(m == 'POST' for m, _ in reqs) and not any('email=' in u for _, u in reqs), f'without JS the form POSTs and keeps PII out of the URL {reqs}')
    ctx.close()

    browser.close()

print('FAILURES:', fails)
sys.exit(1 if fails else 0)

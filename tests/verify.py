import sys
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'https://versalo-landing-x0vp.netlify.app/'; fails=[]
def check(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg); c or fails.append(msg)
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True)
    pg.goto(url)
    check(pg.locator('h1').inner_text()=='Sell in 30 languages by Friday','headline exact')
    check(pg.locator('.card').count()==3,'three benefit blocks')
    check('Starter' in pg.inner_text('.price-card') and '$19/month' in pg.inner_text('.price-card') and '$19' in pg.inner_text('.price-card') and '/month' in pg.inner_text('.price-card'),'pricing card Starter $19/month')
    sw=pg.evaluate('document.documentElement.scrollWidth'); check(sw<=390,f'no horizontal scroll at 390 (scrollWidth={sw})')
    wide=pg.evaluate('[...document.querySelectorAll("body *")].filter(e=>e.getBoundingClientRect().right>390.5).map(e=>e.tagName+"."+e.className)')
    check(not wide,f'no element past 390px {wide}')
    pg.screenshot(path='mobile.png',full_page=True)
    # empty submit
    pg.click('button[type=submit]')
    check(pg.inner_text('#name-error')!='' and pg.inner_text('#email-error')!='','empty form shows both errors')
    check(pg.evaluate('window.dataLayer.length')==0,'no dataLayer push on invalid')
    pg.fill('#name','Taras'); 
    for bad in ['abc','a@b','a b@c.com','@x.com']:
        pg.fill('#email',bad); pg.click('button[type=submit]')
        check(pg.inner_text('#email-error')!='' and pg.inner_text('#name-error')=='',f'invalid email "{bad}" -> error only on email')
    pg.fill('#name','   '); pg.fill('#email','t@shop.com'); pg.click('button[type=submit]')
    check(pg.inner_text('#name-error')!='' and pg.inner_text('#email-error')=='','whitespace name -> error only on name')
    pg.screenshot(path='errors.png',full_page=False, clip={'x':0,'y':pg.locator('#signup-form').bounding_box()['y'],'width':390,'height':420})
    nav=[]; pg.on('framenavigated',lambda f: nav.append(f.url))
    pg.fill('#name','Taras'); pg.click('button[type=submit]')
    check(pg.is_visible('#signup-success'),'success message visible')
    check(not nav,'no page reload')
    dl=pg.evaluate('window.dataLayer'); check(dl==[{'event':'generate_lead','plan':'starter'}],f'dataLayer exactly {dl}')
    h=pg.evaluate('''()=>({t:document.title,d:document.querySelector('meta[name=description]')?.content,ot:document.querySelector('meta[property="og:title"]')?.content,od:document.querySelector('meta[property="og:description"]')?.content,oi:document.querySelector('meta[property="og:image"]')?.content,c:document.querySelector('link[rel=canonical]')?.href})''')
    check(all(h.values()),f'head tags present {h}')
    b.close()
print('FAILURES:',fails)
sys.exit(1 if fails else 0)

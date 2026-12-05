import asyncio,sys,json
from playwright.async_api import async_playwright
JS='''() => [...document.querySelectorAll('[data-testid="property-card"]')].map(c=>{
 const q=s=>c.querySelector(s);
 const stars=q('[data-testid="rating-stars"]')||q('[data-testid="rating-squares"]');
 return {name:(q('[data-testid="title"]')||{}).innerText,
  stars: stars? stars.querySelectorAll('span,svg').length : null,
  starsLabel: stars? (stars.getAttribute('aria-label')||stars.parentElement.getAttribute('aria-label')):null,
  price:(q('[data-testid="price-and-discounted-price"]')||{}).innerText,
  tax:(q('[data-testid="taxes-and-charges"]')||{}).innerText,
  addr:(q('[data-testid="address"]')||{}).innerText}})'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",locale='en-IN')
        await pg.goto(sys.argv[1],timeout=60000); await pg.wait_for_timeout(6000)
        r=await pg.evaluate(JS); print(len(r)); [print(x) for x in r[:30]]
        h=await pg.inner_html('[data-testid="property-card"]') if r else ''
        open('bkcard.html','w').write(h)
        await b.close()
asyncio.run(main())

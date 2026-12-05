"""Cross-check: Booking.com public search results by star class (advertised asking prices, pre-tax).
Usage: python3 collect_booking.py <worker> <n_workers>"""
import asyncio,json,sys,os,urllib.parse,datetime
from playwright.async_api import async_playwright
from cities import CITIES
DATES=json.loads(os.environ.get('BDATES','[["2026-12-16","2026-12-17"],["2027-01-16","2027-01-17"]]'))
CLASSES={'budget':'class=1;class=2','midscale':'class=3','upscale':'class=4','luxury':'class=5'}
SEARCH={'delhi':'New Delhi','gurugram':'Gurgaon','bengaluru':'Bangalore','mysuru':'Mysore','thiruvananthapuram':'Trivandrum','kevadia':'Kevadia'}
OUT=os.environ.get('OUT','raw/booking')
JS='''() => [...document.querySelectorAll('[data-testid="property-card"]')].map(c=>{
 const q=s=>c.querySelector(s);
 const st=q('[data-testid="rating-stars"]')||q('[data-testid="rating-squares"]');
 const lab=st?(st.getAttribute('aria-label')||(st.parentElement&&st.parentElement.getAttribute('aria-label'))||''):'';
 const pb=q('[data-testid="availability-rate-information"]')||(q('[data-testid="price-and-discounted-price"]')||{}).parentElement;
 return {name:(q('[data-testid="title"]')||{}).innerText,stars:st?st.children.length:null,starsLabel:lab,
  squares:!!q('[data-testid="rating-squares"]'),
  price:(q('[data-testid="price-and-discounted-price"]')||{}).innerText||null,
  block:pb?pb.innerText:null,
  tax:(q('[data-testid="taxes-and-charges"]')||{}).innerText||null,
  dist:(q('[data-testid="distance"]')||{}).innerText||null}})'''
async def main():
    w,n=int(sys.argv[1]),int(sys.argv[2])
    jobs=[(c,ci,co,k) for c in CITIES for ci,co in DATES for k in CLASSES][w::n]
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=["--no-sandbox"])
        for i,(c,ci,co,k) in enumerate(jobs):
            fn=f'{OUT}/{c[0]}_{ci}_{k}.json'
            if os.path.exists(fn): continue
            ss=SEARCH.get(c[0],c[1])
            q=dict(ss=ss,checkin=ci,checkout=co,group_adults=2,no_rooms=1,group_children=0,selected_currency='INR',lang='en-gb',nflt=CLASSES[k])
            url='https://www.booking.com/searchresults.html?'+urllib.parse.urlencode(q)
            pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",locale='en-GB')
            r=[];h1='';blocked=False
            try:
                await pg.goto(url,timeout=60000); await pg.wait_for_timeout(6000)
                try: await pg.wait_for_selector('h1',timeout=15000)
                except: pass
                await pg.wait_for_timeout(1500)
                r=await pg.evaluate(JS)
                h1=await pg.evaluate("()=>{const e=document.querySelector('h1');return e?e.innerText:''}")
                body=(await pg.inner_text('body'))[:3000].lower()
                blocked=('captcha' in body) or ('are you a robot' in body) or ('challenge' in body and not r)
            except Exception as e: print('ERR',c[0],ci,k,str(e)[:80],flush=True)
            await pg.close()
            json.dump(dict(source='booking.com',city_id=c[0],checkin=ci,checkout=co,category=k,url=url,h1=h1,blocked=blocked,collected_at=datetime.datetime.now().isoformat(timespec='seconds'),cards=r),open(fn,'w'))
            print(c[0],ci,k,len(r),'|',h1[:60],'BLOCKED' if blocked else '',flush=True)
            if i%15==14:
                await b.close(); b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=["--no-sandbox"])
        await b.close()
asyncio.run(main())

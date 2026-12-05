"""Collect Cleartrip public search results (advertised asking prices) by scrolling the normal results page.
Usage: python3 collect_cleartrip.py <worker_idx> <n_workers> [pages]"""
import asyncio,json,sys,os,urllib.parse
from playwright.async_api import async_playwright
from cities import CITIES
CODES=json.load(open(os.path.join(os.path.dirname(__file__) or '.','ctcodes.json')))
DATES=json.loads(os.environ.get('DATES','[["2026-12-16","2026-12-17"],["2026-12-19","2026-12-20"],["2027-01-13","2027-01-14"],["2027-01-16","2027-01-17"]]'))
OUT=os.environ.get('OUT','raw/cleartrip')
def dmy(d): y,m,dd=d.split('-'); return f'{dd}/{m}/{y}'
def cards(o,out):
    if isinstance(o,dict):
        if o.get('type')=='HOTEL_CARD' and isinstance(o.get('data'),dict) and 'priceInfo' in o['data']:
            dd=o['data']; pi=dd['priceInfo'].get('data',{}) or {}
            ev=(o.get('ravenTracking') or {}).get('eventData',{}) or {}
            out.append(dict(id=ev.get('h_hotel_id'),name=dd.get('name'),star=dd.get('starRating'),ptype=dd.get('propertyType'),
              city=dd.get('city'),price=pi.get('price'),slashed=pi.get('slashedPrice'),ct_coupon=ev.get('h_ct_discount'),
              supplier_disc=ev.get('h_supplier_discount'),taxes=ev.get('h_taxes'),sub=dd.get('hotelSubInfo')))
            return
        for v in o.values(): cards(v,out)
    elif isinstance(o,list):
        for v in o: cards(v,out)
async def one(b,c,ci,co,pages):
    code=CODES.get(c[0])
    fn=f'{OUT}/{c[0]}_{ci}.json'
    if os.path.exists(fn) or not code: return
    city,state=code[2],code[3]
    q=dict(city=city,state=state,country='IN',dest_code=code[0],chk_in=dmy(ci),chk_out=dmy(co),adults1=2,children1=0,num_rooms=1)
    url='https://www.cleartrip.com/hotels/results?'+urllib.parse.urlencode(q)
    pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
    got=[];reqs=[]
    async def onresp(r):
        if 'orchestrator/v2/search' in r.url:
            try:
                d=await r.json(); out=[]; cards(d,out); got.extend(out)
                try: reqs.append(json.loads(r.request.post_data).get('pageNo'))
                except: pass
            except Exception as e: pass
    pg.on('response',onresp)
    try:
        await pg.goto(url,timeout=60000); await pg.wait_for_timeout(7000)
        for i in range(pages-1):
            await pg.mouse.wheel(0,30000); await pg.wait_for_timeout(3500)
    except Exception as e: print('ERR',c[0],ci,str(e)[:80],flush=True)
    await pg.close()
    json.dump(dict(source='cleartrip',city_id=c[0],checkin=ci,checkout=co,url=url,pages=reqs,collected_at=__import__('datetime').datetime.now().isoformat(timespec='seconds'),cards=got),open(fn,'w'))
    print(c[0],ci,len(got),'pages',reqs,flush=True)
async def main():
    w,n=int(sys.argv[1]),int(sys.argv[2]); pages=int(sys.argv[3]) if len(sys.argv)>3 else 7
    jobs=[(c,ci,co) for c in CITIES for ci,co in DATES]
    jobs=jobs[w::n]
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=["--no-sandbox"])
        for k,(c,ci,co) in enumerate(jobs):
            await one(b,c,ci,co,pages)
            if k%10==9:
                await b.close(); b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=["--no-sandbox"])
        await b.close()
asyncio.run(main())

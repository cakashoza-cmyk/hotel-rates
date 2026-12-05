import asyncio,json,sys
from playwright.async_api import async_playwright
url=sys.argv[1]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        caps=[]
        async def onresp(r):
            ct=r.headers.get('content-type','')
            if 'json' in ct:
                try:
                    t=await r.text(); caps.append((r.request.method,r.url,len(t),t))
                except: pass
        pg.on('response',onresp)
        await pg.goto(url,timeout=60000)
        await pg.wait_for_timeout(15000)
        for m,u,l,t in caps: print(m,l,u[:160])
        big=sorted(caps,key=lambda x:-x[2])[:3]
        for i,(m,u,l,t) in enumerate(big): open(f'cap{i}.json','w').write(t)
        print('title',await pg.title())
        await pg.screenshot(path='probe.png')
        await b.close()
asyncio.run(main())

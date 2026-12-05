import asyncio,json,sys
from playwright.async_api import async_playwright
url=sys.argv[1]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        def onreq(r):
            if 'orchestrator' in r.url:
                print('URL',r.url); print('HDR',json.dumps({k:v for k,v in r.headers.items() if k.lower() not in ('cookie',)})); print('BODY',r.post_data)
        pg.on('request',onreq)
        await pg.goto(url,timeout=60000)
        await pg.wait_for_timeout(8000)
        await pg.mouse.wheel(0,20000); await pg.wait_for_timeout(5000)
        await pg.mouse.wheel(0,20000); await pg.wait_for_timeout(5000)
        await b.close()
asyncio.run(main())

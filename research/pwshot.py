import asyncio,sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        for i,u in enumerate(sys.argv[1:]):
            pg=await b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
            try:
                await pg.goto(u,timeout=45000); await pg.wait_for_timeout(10000)
                t=await pg.inner_text('body'); 
                print(i,'TITLE',await pg.title(),'| len',len(t),'| rupee',t.count('₹'),'| captcha' if 'captcha' in t.lower() or 'robot' in t.lower() else '', u[:80])
                await pg.screenshot(path=f'plat{i}.png')
            except Exception as e: print(i,'ERR',str(e)[:100],u[:80])
            await pg.close()
        await b.close()
asyncio.run(main())

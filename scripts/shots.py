import asyncio,sys
from playwright.async_api import async_playwright
P=sys.argv[1] if len(sys.argv)>1 else '8767'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        pg=await b.new_page(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True)
        await pg.goto(f'http://localhost:{P}/?theme=light'); await pg.wait_for_timeout(5000)
        await pg.screenshot(path='shots/mobile-light-map.png')
        pg2=await b.new_page(viewport={'width':1440,'height':1500})
        await pg2.goto(f'http://localhost:{P}/?theme=dark&city=surat'); await pg2.wait_for_timeout(5000)
        await pg2.screenshot(path='shots/desktop-dark-city-panel.png')
        await pg2.goto(f'http://localhost:{P}/?theme=light&view=check&city=surat'); await pg2.wait_for_timeout(1500)
        await pg2.fill('#ck-arr','4500'); await pg2.fill('#ck-occ','72'); await pg2.select_option('#ck-cat','midscale'); await pg2.click('#ck-go'); await pg2.wait_for_timeout(500)
        await pg2.screenshot(path='shots/desktop-light-check.png')
        await b.close()
asyncio.run(main())

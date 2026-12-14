import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1280,'height':860})
        errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.on('console',lambda m:errs.append('console:'+m.text) if m.type=='error' else None)
        await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())
        await pg.goto(''+__import__('pathlib').Path(__file__).resolve().parent.parent.joinpath('index.html').as_uri()+'')
        await pg.wait_for_timeout(600)
        await pg.screenshot(path='/tmp/hexdelve-s1_home.png')
        await pg.click('#solo')
        for cls,name in [('knight','Brann'),('mage','Ilsa'),('cleric','Tove')]:
            await pg.click(f'.cls[data-k={cls}]'); await pg.fill('#hname',name); await pg.click('#addb')
        await pg.screenshot(path='/tmp/hexdelve-s2_lobby.png',full_page=True)
        await pg.click('#startb'); await pg.wait_for_timeout(400)
        await pg.screenshot(path='/tmp/hexdelve-s3_game.png')
        # click around: try moving toward random lit cells by clicking on canvas many times
        box=await pg.locator('#cv').bounding_box()
        import random
        random.seed(3)
        for i in range(120):
            mode=await pg.text_content('#gmode')
            if 'Combat' in mode:
                # try skills then end turn
                btns=pg.locator('#actions .sk:not([disabled])')
                n=await btns.count()
                if n and random.random()<.7:
                    await btns.nth(random.randrange(n)).click()
                    for k in range(25):
                        await pg.mouse.click(box['x']+random.random()*box['width'],box['y']+random.random()*box['height'])
                        if not await pg.locator('#actions .sk[aria-pressed=true]').count(): break
                    await pg.keyboard.press('Escape')
                else:
                    e=pg.locator('#turnbox button')
                    if await e.count(): await e.first.click()
            else:
                await pg.mouse.click(box['x']+random.random()*box['width'],box['y']+random.random()*box['height'])
            await pg.wait_for_timeout(30)
            if not await pg.locator('#over').is_hidden(): break
        await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/hexdelve-s4_later.png')
        await pg.set_viewport_size({'width':390,'height':844}); await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/hexdelve-s5_mobile.png')
        print('mode',await pg.text_content('#gmode'),await pg.text_content('#gfloor'))
        print('errors',errs[:10])
        await b.close()
asyncio.run(main())

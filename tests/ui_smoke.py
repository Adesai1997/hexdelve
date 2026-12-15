import asyncio, json, math, pathlib, subprocess
from playwright.async_api import async_playwright
# A solo save with the knight one step from a chest. geared: every slot worn and a few things in the bag. v1: a save from before loot
def save(geared=False,v1=False):
    js="""const L=require('./logic.js'),geared=%s,v1=%s;let S,c;
      for(let k=0;k<200;k++){S=L.newState('solo','solo');S.solo=true;for(const c of['knight','rogue'])L.apply(S,'solo',{t:'add',cls:c,name:c==='knight'?'Brann':'Sly'});L.apply(S,'solo',{t:'start'});c=S.loot.find(l=>l.k==='chest');if(c)break}
      S.foes=[];S.mode='explore';S.seen='1'.repeat(L.W*L.H);const m=L.mapOf(S),h=S.heroes[0],n=L.cellsWithin(c.x,c.y,1).filter(([x,y])=>m.t[L.I(x,y)]&&L.hd(x,y,c.x,c.y)===1);[h.x,h.y]=n[0];
      if(geared){const R=L.rng(5);L.SLOTS.forEach((s,i)=>L.wear(h,s,L.genItem(R,1,{id:'w'+i,slot:s,cls:'knight',min:1})));S.bag=[L.genItem(R,3,{id:'b0',slot:'weapon',cls:'rogue',min:2}),L.genItem(R,3,{id:'b1',slot:'armor',min:3}),L.genItem(R,2,{id:'b2',slot:'weapon',cls:'knight',min:1}),L.genItem(R,1,{id:'b3',slot:'trinket'})]}
      if(v1){S.v=1;delete S.bag;delete S.rc;delete S.found;S.heroes.forEach(h=>{delete h.eq;h.items=['Whetstone'];h.pow++})}
      console.log(JSON.stringify({S,c}))"""%(str(geared).lower(),str(v1).lower())
    return json.loads(subprocess.run(['node','-e',js],cwd=pathlib.Path(__file__).resolve().parent,capture_output=True,text=True,check=True).stdout)
async def load(pg,raw):
    await pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",raw); await pg.reload(); await pg.wait_for_timeout(300)
    if not await pg.locator('#home').is_hidden(): await pg.click('#solo')
    await pg.wait_for_timeout(200)
async def click_cell(pg,x,y):
    await pg.locator('#cv').scroll_into_view_if_needed(); b=await pg.locator('#cv').bounding_box(); q=math.sqrt(3); s=b['width']/(1.8+q*26.5)
    px,py=.9*s+s*q*(x+.5*(y&1))+s*q/2,.9*s+s+1.5*s*y
    await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{clientX:r.left+x,clientY:r.top+y,bubbles:true}))}",[px,py]); await pg.wait_for_timeout(200)
async def loot(pg):
    state=lambda:pg.evaluate("()=>JSON.parse(localStorage.getItem('hexdelve-solo'))")
    wide=lambda:pg.evaluate("()=>document.documentElement.scrollWidth-innerWidth")
    for size in({'width':1280,'height':860},{'width':375,'height':780}):
        tag='desktop' if size['width']>900 else 'mobile'; await pg.set_viewport_size(size)
        # an old save with legacy items opens, plays, and the first find is worn at once
        f=save(v1=True); await load(pg,json.dumps(f['S'])); assert 'Whetstone' in await pg.text_content('#selcard')
        await click_cell(pg,f['c']['x'],f['c']['y']); assert not await pg.locator('#find').is_hidden(),'chest dialog missing'
        await pg.screenshot(path=f'/tmp/hexdelve-loot1_{tag}.png'); assert (await state())['v']==2
        await pg.keyboard.press('Escape'); assert await pg.locator('#find').is_hidden(),'Escape must close the dialog'
        # full slots: compare, equip from the dialog or bag, drop takes two taps, take off
        f=save(geared=True); await load(pg,json.dumps(f['S'])); await click_cell(pg,f['c']['x'],f['c']['y'])
        assert not await pg.locator('#find').is_hidden(); await pg.screenshot(path=f'/tmp/hexdelve-loot2_{tag}.png')
        assert await wide()<=0,'page scrolls sideways'
        await pg.click('#find [data-fk=close]'); await pg.screenshot(path=f'/tmp/hexdelve-loot3_{tag}.png',full_page=True)
        assert await pg.locator('#bag [data-fk=eqb0]').is_disabled() and 'can’t use this' in await pg.text_content('#bag'),'class note missing'
        n=len((await state())['bag']); await pg.click('#bag [data-fk=eqb1]'); S=await state(); assert S['heroes'][0]['eq']['armor']['id']=='b1' and len(S['bag'])==n
        await pg.click('#bag [data-fk=drb3]'); assert len((await state())['bag'])==n
        await pg.click('#bag [data-fk=drb3]'); assert len((await state())['bag'])==n,'a double tap must not drop'
        await pg.wait_for_timeout(450); await pg.click('#bag [data-fk=drb3]'); assert len((await state())['bag'])==n-1
        await pg.click('#selcard [data-fk=offarmor]'); S=await state(); assert S['heroes'][0]['eq']['armor'] is None and len(S['bag'])==n
        small=await pg.evaluate("()=>[...document.querySelectorAll('.side button,.side summary')].filter(b=>b.getBoundingClientRect().height<44).length"); assert not small,'small touch targets'
        assert await wide()<=0
        # combat locks gear
        S['mode']='combat'; S['round']=1; await load(pg,json.dumps(S)); assert await pg.locator('#bag .btn:not([disabled])').count()==0 and 'fight is over' in await pg.text_content('#bag')
    for raw in('{bad','[]','7','null','{"v":1}','{"v":9,"phase":"rift","heroes":[{}]}','{"v":1,"phase":"play","heroes":[null]}'):
        await load(pg,raw); assert not await pg.locator('#lobby').is_hidden(),'odd save must fall back to a new party: '+raw
    print('loot ui ok')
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
        await loot(pg)
        errs=list(dict.fromkeys(errs)); print('errors',errs[:10])
        await b.close()
asyncio.run(main())

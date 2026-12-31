# Drives the real page in headless Chromium and checks what it does. Usage: python3 tests/ui_smoke.py [section ...]   (exits non-zero if any section fails)
# ENGINE=firefox or ENGINE=webkit runs it in Playwright's Firefox or WebKit instead (not a gate): sections that need Chromium are skipped, named and counted. HEXPAGE=<path> runs it against another copy of the page
# Every section has pages of its own, so they run side by side and in any order. Screenshots go to /tmp/hexdelve-*.png to look at. They are not the check.
import asyncio, json, math, os, pathlib, sys, time, traceback
from playwright.async_api import async_playwright
PAGE=pathlib.Path(os.environ['HEXPAGE']).resolve().as_uri() if os.environ.get('HEXPAGE') else pathlib.Path(__file__).resolve().parent.parent.joinpath('index.html').as_uri()
ENGINE=os.environ.get('ENGINE','chromium')
async def node(js):
    p=await asyncio.create_subprocess_exec('node','-e',"const L=require('./logic.js'),{W,H,I}=L;"+js,cwd=pathlib.Path(__file__).resolve().parent,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE); out,err=await p.communicate(); assert p.returncode==0,err.decode()[-600:]; return json.loads(out)
# Waiting. A solo move is done and saved within the click, so the next frames show all there is to see. What has to wait for a timer of the page still sleeps for longer than that timer
async def settle(pg): await pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r))))")
async def until(f,what,t=15):
    e=time.time()+t
    while not await f(): assert time.time()<e,'timed out: '+what; await asyncio.sleep(.03)
# The page tells a double tap by its clock. stop() freezes it, soon() moves it on to where a slow second tap would come, later() to where a tap of its own would, and tick() lets it run again, so it is the same on any machine
# anew(): what comes next is not the second half of what came before. Scripts bring two far buttons under the pointer faster than any hand
async def anew(pg): await pg.evaluate("()=>document.body.click()")
async def stop(pg): await pg.evaluate("()=>{const t=performance.now();performance.now=()=>t}")
async def soon(pg): await pg.evaluate("()=>{const t=performance.now()+300;performance.now=()=>t}")
async def later(pg): await pg.evaluate("()=>{const t=performance.now()+500;performance.now=()=>t}")
async def tick(pg): await pg.evaluate("()=>{delete performance.now}"); await anew(pg)
# The same dice on every run
DICE="(()=>{let a=20261217;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}})()"
# The lowest contrast of any text or placeholder in what q finds, with see-through layers worked in
async def contrast(pg,q): return await pg.evaluate("""q=>{const P=c=>{const m=c.match(/[\\d.]+/g).map(Number);return m.length<4?[...m,1]:m},mix=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])),L=c=>c.reduce((s,v,i)=>{v/=255;return s+[.2126,.7152,.0722][i]*(v<=.04045?v/12.92:((v+.055)/1.055)**2.4)},0);
  return Math.min(...[...document.querySelectorAll(q)].flatMap(t=>[t,...t.querySelectorAll('*')]).filter(e=>e.placeholder||[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())).map(e=>{const w=e.placeholder?getComputedStyle(e,'::placeholder'):null,up=[];for(let p=e;p;p=p.parentElement)up.unshift(getComputedStyle(p));let bg=[0,0,0],o=w?+w.opacity:1;for(const c of up){bg=mix(P(c.backgroundColor),bg);o*=+c.opacity}const f=P((w||up[up.length-1]).color),a=L(mix([...f.slice(0,3),f[3]*o],bg)),b=L(bg);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}))}""",q)
# Just enough of the platform for online play: one document store, and player 'me'
MOCK="""(()=>{const D={},subs={},snap=k=>({exists:!!D[k],data:()=>D[k],metadata:{fromCache:false}});window.__set=(k,v)=>{D[k]=v;(subs[k]||[]).forEach(f=>f(snap(k)))};window.__get=k=>D[k];
const db={doc:k=>({get:async()=>snap(k),set:async v=>window.__set(k,JSON.parse(JSON.stringify(v))),onSnapshot:f=>{(subs[k]=subs[k]||[]).push(f);setTimeout(()=>f(snap(k)),5);return()=>{subs[k]=subs[k].filter(x=>x!==f)}},acquire:async()=>({acquired:true})}),collection:()=>({where:()=>({orderBy:()=>({limit:()=>({onSnapshot:f=>{f({docs:[]});return()=>{}}})})})})};
window.claude={use:async n=>n==='db'?db:{id:async()=>'me',can:async()=>true}}})()"""
# A solo save with the knight one step from a chest. geared: every slot worn and a few things in the bag. v1: a save from before loot
async def save(geared=False,v1=False):
    return await node("""const geared=%s,v1=%s;let S,c;
      for(let k=0;k<200;k++){S=L.newState('solo','solo');S.solo=true;for(const c of['knight','rogue'])L.apply(S,'solo',{t:'add',cls:c,name:c==='knight'?'Brann':'Sly'});L.apply(S,'solo',{t:'start'});c=S.loot.find(l=>l.k==='chest');if(c)break}
      S.foes=[];S.mode='explore';S.seen='1'.repeat(L.W*L.H);const m=L.mapOf(S),h=S.heroes[0],n=L.cellsWithin(c.x,c.y,1).filter(([x,y])=>m.t[L.I(x,y)]&&L.hd(x,y,c.x,c.y)===1);[h.x,h.y]=n[0];
      if(geared){const R=L.rng(5);L.SLOTS.forEach((s,i)=>L.wear(h,s,L.genItem(R,1,{id:'w'+i,slot:s,cls:'knight',min:1})));S.bag=[L.genItem(R,3,{id:'b0',slot:'weapon',cls:'rogue',min:2}),L.genItem(R,3,{id:'b1',slot:'armor',min:3}),L.genItem(R,2,{id:'b2',slot:'weapon',cls:'knight',min:1}),L.genItem(R,1,{id:'b3',slot:'trinket'})]}
      if(v1){S.v=1;delete S.bag;delete S.rc;delete S.found;S.heroes.forEach(h=>{delete h.eq;h.items=['Whetstone'];h.pow++})}
      console.log(JSON.stringify({S,c}))"""%(str(geared).lower(),str(v1).lower()))
async def load(pg,raw):
    await pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",raw); await pg.reload(); await settle(pg)
    if not await pg.locator('#home').is_hidden(): await pg.click('#solo'); await anew(pg)
    await settle(pg)
async def click_cell(pg,x,y):
    await pg.locator('#cv').scroll_into_view_if_needed(); b=await pg.locator('#cv').bounding_box(); q=math.sqrt(3); s=b['width']/(1.8+q*26.5)
    px,py=.9*s+s*q*(x+.5*(y&1))+s*q/2,.9*s+s+1.5*s*y
    await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{clientX:r.left+x,clientY:r.top+y,bubbles:true}))}",[px,py]); await settle(pg)
# Is hex x,y on screen, inside the map box and clear of the hint line?
async def seen(pg,x,y): return await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv').getBoundingClientRect(),m=document.querySelector('#mapw').getBoundingClientRect(),h=document.querySelector('.hint').getBoundingClientRect(),q=Math.sqrt(3),s=c.width/(1.8+q*26.5);const X=c.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,Y=c.top+.9*s+s+1.5*s*y;return X>=m.left&&X<=m.right&&Y>=m.top&&Y<=h.top&&Y>=0&&Y<=innerHeight}",[x,y])
async def state(pg): return await pg.evaluate("()=>JSON.parse(localStorage.getItem('hexdelve-solo'))")
# How far the page scrolls sideways. Against the layout width, not innerWidth: a phone zooms out to show a page that got wider, and innerWidth grows with it
async def wide(pg): return await pg.evaluate("()=>{const d=document.documentElement;return d.scrollWidth-d.clientWidth}")
async def loot(pg,narrow):
    tag='mobile' if narrow else 'desktop'
    # an old save with legacy items opens, plays, and the first find is worn at once
    f=await save(v1=True); await load(pg,json.dumps(f['S'])); assert 'Whetstone' in await pg.text_content('#selcard')
    await click_cell(pg,f['c']['x'],f['c']['y']); assert not await pg.locator('#find').is_hidden(),'chest dialog missing'
    await pg.screenshot(path=f'/tmp/hexdelve-loot1_{tag}.png'); assert (await state(pg))['v']==await node("console.log(L.newState('t','p').v)"),'brought up to the save version of this page'
    await pg.keyboard.press('Escape'); assert await pg.locator('#find').is_hidden(),'Escape must close the dialog'
    # full slots: compare, equip from the dialog or bag, drop takes two taps, take off
    f=await save(geared=True); await load(pg,json.dumps(f['S'])); await click_cell(pg,f['c']['x'],f['c']['y'])
    assert not await pg.locator('#find').is_hidden(); await pg.screenshot(path=f'/tmp/hexdelve-loot2_{tag}.png')
    assert await wide(pg)<=0,'page scrolls sideways'
    await pg.click('#find [data-fk=close]'); await pg.screenshot(path=f'/tmp/hexdelve-loot3_{tag}.png',full_page=True)
    assert await pg.locator('#bag [data-fk=eqb0]').is_disabled() and 'can’t use this' in await pg.text_content('#bag'),'class note missing'
    n=len((await state(pg))['bag']); await pg.click('#bag [data-fk=eqb1]'); S=await state(pg); assert S['heroes'][0]['eq']['armor']['id']=='b1' and len(S['bag'])==n
    await anew(pg); await stop(pg); await pg.click('#bag [data-fk=drb3]'); assert len((await state(pg))['bag'])==n
    await soon(pg); await pg.click('#bag [data-fk=drb3]'); assert len((await state(pg))['bag'])==n,'a double tap must not drop'
    await tick(pg); await pg.wait_for_timeout(450); await pg.click('#bag [data-fk=drb3]'); assert len((await state(pg))['bag'])==n-1
    await pg.click('#selcard [data-fk=offarmor]'); S=await state(pg); assert S['heroes'][0]['eq']['armor'] is None and len(S['bag'])==n
    small=await pg.evaluate("()=>[...document.querySelectorAll('.side button,.side summary')].filter(b=>b.getBoundingClientRect().height<44).length"); assert not small,'small touch targets'
    assert await wide(pg)<=0
    # combat locks gear
    S['mode']='combat'; S['round']=1; await load(pg,json.dumps(S)); assert await pg.locator('#bag .btn:not([disabled])').count()==0 and 'fight is over' in await pg.text_content('#bag')
    # caps across gear: the item says what it has, and what the hero would really gain beside it
    f=await save(geared=True); S=f['S']; h=S['heroes'][0]; h['eq']['weapon']['st'].update(crit=30,leech=20); [h['eq']['trinket']['st'].pop(k,None) for k in('crit','leech')]; t=next(b for b in S['bag'] if b['id']=='b3'); t['st'].update(crit=30,leech=20)
    await load(pg,json.dumps(S)); c=await pg.locator('#bag .item',has=pg.locator('[data-fk=eqb3]')).locator('.cmp').text_content()
    assert '+30% crit chance (+20% with your gear)' in c and '+20% lifesteal (+5% with your gear)' in c and c.count('with your gear')==2,c; assert await wide(pg)<=0,'page scrolls sideways'
    await pg.locator('#bag .item',has=pg.locator('[data-fk=eqb3]')).screenshot(path=f'/tmp/hexdelve-loot4_caps_{tag}.png')
# Keys that leave an open chest or level-up choice backwards reach the side panel, and what they reach is not under the panel, which is fixed over the bottom of a phone. A tap focuses where it is and scrolls nothing
CLEAR="()=>{const a=document.activeElement,r=a.getBoundingClientRect(),p=[...document.querySelectorAll('.find:not([hidden])')].map(f=>f.getBoundingClientRect());return{fk:a.dataset.fk||a.id||a.tagName,inside:!!a.closest('.find'),under:p.some(f=>r.bottom>f.top&&r.top<f.bottom&&r.right>f.left&&r.left<f.right),seen:r.top>-1&&r.bottom<innerHeight+1,y:scrollY,at:[r.top,r.bottom,...p.map(f=>f.top)].map(Math.round)}}"
async def clear(party,*pgs):
    f=await save(geared=True); S=f['S']; h=S['heroes'][0]; T=json.loads(json.dumps(S)); T['heroes'][0].update(lvl=2,pick=['tough','power','bash'],up=[])
    for pg in pgs:
        K=pg.keyboard; size=await pg.evaluate("()=>innerWidth+'x'+innerHeight")
        async def out(what):
            for i in range(2):
                await K.press('Shift+Tab'); await settle(pg); c=await pg.evaluate(CLEAR)
                assert not c['inside'] and not c['under'] and c['seen'],f'{what} at {size}, Shift+Tab {i+1}: {c}'
        # the chest, opened by the keyboard cursor
        await load(pg,json.dumps(S)); await pg.locator('#cv').focus(); await K.press('Home')
        for n,(a,b) in((f['c']['y']-h['y'],('ArrowUp','ArrowDown')),(f['c']['x']-h['x'],('ArrowLeft','ArrowRight'))):
            for _ in range(abs(n)): await K.press(b if n>0 else a)
        await K.press('Enter'); await settle(pg); assert await pg.locator('#find').is_visible(),f'the chest at {size}'; await out('the chest')
        await pg.screenshot(path=f'/tmp/hexdelve-s13_clear_chest_{size}.png')
        # the level-up choice, from its first upgrade
        await load(pg,json.dumps(T)); await pg.focus('[data-fk=lvl]'); await K.press('Enter'); await settle(pg); assert await pg.locator('#lvl').is_visible(),f'the choice at {size}'
        await pg.focus('#lvl [data-fk=uptough]'); await out('the level-up choice')
        # a click is no key: the Keys list, pressed where it peeks out above the panel, opens where it is and the page stays put. On a wide screen nothing of the side panel lies under it
        if size=='1280x860': continue
        await load(pg,json.dumps(T)); await pg.locator('[data-fk=lvl]').click(); await settle(pg)
        x,y=await pg.evaluate("()=>{const s=document.querySelector('#keys summary'),p=document.querySelector('#lvl').getBoundingClientRect();scrollBy({top:s.getBoundingClientRect().top-p.top+20,behavior:'instant'});const r=s.getBoundingClientRect();return[(r.left+r.right)/2,r.top+8]}")
        await settle(pg); was=await pg.evaluate("scrollY"); await pg.mouse.click(x,y); await settle(pg); c=await pg.evaluate(CLEAR)
        assert c['fk']=='SUMMARY' and c['under'] and c['y']==was and await pg.evaluate("document.querySelector('#keys').open"),f'a click under the panel at {size}: {c}, the page was at {was}'
    await rebuilt(party,f)
# Only a key lifts. Another player's move builds the panels anew and puts the focus back without one, and the page stays where it is, even with that focus under the open chest: the wheel took it there, which is no tap. Real time goes by first (the clock runs: no stop() here), so the last key is long past
async def rebuilt(pg,f):
    S=json.loads(json.dumps(f['S'])); h=S['heroes'][0]; K=pg.keyboard; del S['solo']; S.update(code='abcde',rev=1); [x.update(owner=o) for x,o in zip(S['heroes'],('me','you'))]
    async def push(): await pg.evaluate("()=>{const s=JSON.parse(JSON.stringify(window.__get('g/abcde')));s.rev++;window.__set('g/abcde',s)}"); await settle(pg)
    await pg.evaluate("s=>window.__set('g/abcde',s)",S); await pg.evaluate("location.hash='party-abcde'"); await pg.wait_for_selector('.prow'); await settle(pg)
    await pg.locator('#cv').focus(); await K.press('Home')
    for n,(a,b) in((f['c']['y']-h['y'],('ArrowUp','ArrowDown')),(f['c']['x']-h['x'],('ArrowLeft','ArrowRight'))):
        for _ in range(abs(n)): await K.press(b if n>0 else a)
    await K.press('Enter'); await pg.wait_for_selector('#find:not([hidden])'); await settle(pg)
    for i in range(8):# back to a button of the side panel, which a move builds anew
        await K.press('Shift+Tab'); await settle(pg); c=await pg.evaluate(CLEAR)
        if await pg.evaluate("()=>!!document.activeElement.closest('.side [data-fk]')"): break
    else: assert False,f'Shift+Tab reaches no button of the side panel: {c}'
    async def wheel(c): await pg.mouse.move(100,100); await pg.mouse.wheel(0,c['at'][0]-c['at'][2]-20); await pg.wait_for_timeout(200); c=await pg.evaluate(CLEAR); assert c['under'] and not c['inside'],f'the wheel takes the focus under the chest: {c}'; return c
    # the wheel takes it under the chest, and the keys reach it again: they lift it
    y=(await wheel(c))['y']; await K.press('Shift+Tab'); await K.press('Tab'); await settle(pg); l=await pg.evaluate(CLEAR); assert l['fk']==c['fk'] and l['y']!=y and not l['under'] and l['seen'],f'lifted, online: {l}'
    c=await wheel(l); t=await pg.evaluate("performance.now()"); await pg.wait_for_timeout(700)
    assert await pg.evaluate("performance.now()")-t>500,'the page clock must run here'
    c=await pg.evaluate(CLEAR); assert c['under'] and not c['inside'],f'nothing moves while the time goes by: {c}'
    await pg.evaluate("()=>window.__was=document.activeElement"); await push(); await pg.wait_for_timeout(100); n=await pg.evaluate(CLEAR)
    assert await pg.locator('#find').is_visible() and await pg.evaluate("()=>document.activeElement!==window.__was&&document.activeElement.isConnected"),f'the move builds the panel anew: {n}'
    assert n['fk']==c['fk'] and n['y']==c['y'],f'a rebuild puts the focus back and the page stays put: {c} -> {n}'
# What can't be read as a save must not stop the page
async def oddsaves(pg):
    for raw in('{bad','[]','7','null','{"v":1}','{"v":9,"phase":"rift","heroes":[{}]}','{"v":1,"phase":"play","heroes":[null]}'):
        await load(pg,raw); assert not await pg.locator('#lobby').is_hidden(),'odd save must fall back to a new party: '+raw
# Lobby, start and a walk to a hex from which no foe is seen, as that would cut the walk short
async def opening(pg):
    await pg.screenshot(path='/tmp/hexdelve-s1_home.png'); assert await pg.locator('#home').is_visible(); await pg.click('#solo')
    assert await pg.locator('#startb').is_disabled(),'an empty party must not start'
    heroes=[('knight','Brann'),('mage','Ilsa'),('cleric','Tove')]
    for k,(cls,name) in enumerate(heroes):
        await pg.click(f'.cls[data-k={cls}]'); await pg.fill('#hname',name); await pg.click('#addb')
        assert await pg.text_content('#lcount')==f'{k+1} of 6'; assert (await pg.text_content('#scal .on')).startswith(f'{k+1} hero')
    assert await pg.locator('#lheroes .hc b').all_text_contents()==[n for _,n in heroes]
    t=await pg.text_content('#scalt'); sc=await node("const a=L.scale(1),b=L.scale(6);console.log(JSON.stringify([Math.round(L.roomFoes(6)/L.roomFoes(1)),Math.round((b.hp/a.hp-1)*100),L.apMax(1),L.apMax(2)]))"); assert f'{sc[0]} times' in t and f'{sc[1]}% more' in t and f'{sc[2]} AP a round instead of {sc[3]}' in t,t
    await pg.screenshot(path='/tmp/hexdelve-s2_lobby.png',full_page=True); await pg.click('#startb'); await settle(pg)
    S=await state(pg); assert S['phase']=='play' and S['floor']==1 and [h['name'] for h in S['heroes']]==[n for _,n in heroes]
    assert await pg.locator('#game').is_visible() and await pg.locator('#lobby').is_hidden(); assert await pg.text_content('#gfloor')=='Floor 1 of 3'
    c=await node("const S=%s,h=S.heroes[0],P=L.paths(S,h);let b=0;P.d.forEach((d,i)=>{if(d>P.d[b]&&d<4&&L.canEnd(S,i%%W,i/W|0,h)){const T=JSON.parse(JSON.stringify(S));L.apply(T,'solo',{t:'move',h:h.id,x:i%%W,y:i/W|0});if(T.mode==='explore')b=i}});console.log(JSON.stringify([b%%W,b/W|0]))"%json.dumps(S))
    h=S['heroes'][0]; assert [h['x'],h['y']]!=c; await click_cell(pg,*c); h=(await state(pg))['heroes'][0]; assert [h['x'],h['y']]==c,'the hero must walk to the clicked hex'
    await pg.screenshot(path='/tmp/hexdelve-s3_game.png')
# A fight in the first room: knight and cleric of one player, a rogue fallen beside the knight, a tough goblin next to the knight. other: the cleric belongs to someone else
async def fight(other=False):
    return await node("""const other=%s,S=L.newState('solo','solo');S.solo=true;for(const [c,n] of[['knight','Brann'],['cleric','Tove'],['rogue','Sly']])L.apply(S,'solo',{t:'add',cls:c,name:n});L.apply(S,'solo',{t:'start'});S.seed=S.lseed=S.useed=77;S.log=[];
      const m=L.mapOf(S),c=m.rooms[0].cells,a=c[0],n=c.filter(([x,y])=>L.hd(x,y,...a)===1);S.loot=[];S.seen='1'.repeat(W*H);S.mode='combat';S.round=1;S.ready={};S.heroes.forEach(h=>{h.ap=2;h.mp=h.mv;h.cd={}});
      const put=(u,[x,y])=>{u.x=x;u.y=y};put(S.heroes[0],a);put(S.heroes[1],n[0]);put(S.heroes[2],n[3]);Object.assign(S.heroes[2],{down:true,hp:0,ap:0,mp:0});
      S.foes=[{id:'f',kind:'goblin',x:n[1][0],y:n[1][1],hp:90,mhp:90,dmg:1,arm:0,awake:true,g:1,st:{}}];if(other){delete S.solo;S.code='abcde';S.rev=3;S.heroes.forEach((h,i)=>h.owner=i===1?'you':'me')}console.log(JSON.stringify(S))"""%str(other).lower())
async def combat(pg,touch):
    tag='mobile' if touch else 'desktop'; press=(lambda q:pg.tap(q)) if touch else (lambda q:pg.click(q)); S=await fight(); f=S['foes'][0]; body=S['heroes'][2]; await load(pg,json.dumps(S)); fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||''")
    ask=lambda:pg.locator('#endq').count()
    c=await contrast(pg,'.prow.dn'); assert c>=4.5,f'a fallen hero in the list: {c:.2f}'; assert await pg.evaluate("()=>{const c=q=>getComputedStyle(document.querySelector(q)).color;return c('.prow.dn')!==c('.prow:not(.dn)')}"),'the fallen look different'
    # attack through the UI
    await press('[data-fk=skstrike]'); await click_cell(pg,f['x'],f['y']); T=await state(pg); assert T['foes'][0]['hp']==83 and T['heroes'][0]['ap']==1,'Strike must land'; assert 'AP 1/2' in await pg.text_content('#selcard')
    # the question: asked once, says who, and a double tap is not an answer
    await stop(pg); await press('[data-fk=end]'); assert await pg.text_content('#endq')=='Brann (1 AP) and Tove (2 AP) can still act. End turn anyway?'; await soon(pg); await pg.evaluate("()=>document.querySelector('[data-fk=endyes]').click()"); assert (await state(pg))['round']==1 and await ask()==1; await tick(pg)
    assert await pg.evaluate("s=>{const r=document.querySelector('#turnbox').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+s}",0 if ENGINE=='chromium' else 1),'the question must be on screen'; await pg.screenshot(path=f'/tmp/hexdelve-s4_question_{tag}.png'); assert await wide(pg)<=0,'page scrolls sideways'
    small=await pg.evaluate("()=>[...document.querySelectorAll('.side button')].filter(b=>b.getBoundingClientRect().height<44).length"); assert not small,'small touch targets'
    await press('[data-fk=endno]'); assert await ask()==0 and (await state(pg))['round']==1
    # anything else cancels it: a skill, another hero, the map, an action
    for other in('[data-fk=skstrike]','.prow:nth-child(1)','[data-fk=skhold]'):
        await press('[data-fk=end]'); assert await ask()==1; await press(other); assert await ask()==0,other+' must cancel the question'
    T=await state(pg); assert T['heroes'][0]['ap']==0; await press('[data-fk=end]'); assert await pg.text_content('#endq')=='Tove still has 2 AP. End turn anyway?'; await click_cell(pg,0,0); assert await ask()==0
    # a fallen hero's hex is a place to walk to
    await click_cell(pg,body['x'],body['y']); T=await state(pg); assert [T['heroes'][0]['x'],T['heroes'][0]['y']]==[body['x'],body['y']] and T['heroes'][2]['down']; await pg.locator('#cv').screenshot(path=f'/tmp/hexdelve-s5_body_{tag}.png')
    # keyboard: the safe answer gets focus, Escape hands it back, End turn confirms
    if not touch:
        await pg.focus('[data-fk=end]'); await pg.keyboard.press('Enter'); assert await fk()=='endno'; await pg.keyboard.press('Escape'); assert await ask()==0 and await fk()=='end'
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(450); await pg.keyboard.press('Shift+Tab'); assert await fk()=='endyes'; await pg.keyboard.press('Enter'); assert (await state(pg))['round']==2 and await fk()=='end'
    else:
        await press('[data-fk=end]'); await pg.wait_for_timeout(450); await press('[data-fk=endyes]'); assert (await state(pg))['round']==2
    # nothing left to do: no question
    T=await state(pg); n=T['round']
    for h in T['heroes']: h['ap']=0
    await load(pg,json.dumps(T)); await press('[data-fk=end]'); assert (await state(pg))['round']==n+1,'no AP left, so the turn just ends'
async def stairs(pg):
    f=await node("""const S=L.newState('solo','solo');S.solo=true;for(const c of['knight','ranger'])L.apply(S,'solo',{t:'add',cls:c,name:c});L.apply(S,'solo',{t:'start'});const m=L.mapOf(S),s=S.loot.find(l=>l.k==='stairs');S.foes=[];S.loot=[s];S.mode='explore';S.seen='1'.repeat(W*H);
      const n=L.cellsWithin(s.x,s.y,1).filter(([x,y])=>m.t[I(x,y)]&&L.hd(x,y,s.x,s.y)===1);[S.heroes[0].x,S.heroes[0].y]=n[0];console.log(JSON.stringify({S,s}))""")
    await load(pg,json.dumps(f['S'])); assert await pg.locator('#actions .btn').count()==0; await click_cell(pg,f['s']['x'],f['s']['y']); b=pg.locator('#actions .btn'); assert await b.text_content()=='Descend to floor 2'; await b.click()
    S=await state(pg); assert S['floor']==2 and S['heroes'][0]['lvl']==2 and await pg.text_content('#gfloor')=='Floor 2 of 3'; await pg.screenshot(path='/tmp/hexdelve-s6_floor2.png')
# Level-up choices: the panel opens by itself, can wait, says what changes, and takes a click, a tap or the keyboard
async def level(pg,touch):
    tag='mobile' if touch else 'desktop'; press=(lambda q:pg.tap(q)) if touch else (lambda q:pg.click(q)); box=pg.locator('#lvl'); fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id")
    f=await node("""const S=L.newState('solo','solo');S.solo=true;for(const [c,n] of[['knight','Brann'],['mage','Ilsa']])L.apply(S,'solo',{t:'add',cls:c,name:n});L.apply(S,'solo',{t:'start'});
      for(let k=1;;k++){S.seed=S.lseed=S.useed=k;S.floor=2;S.heroes.forEach(h=>h.lvl=1);L.populate(S);const T=JSON.parse(JSON.stringify(S));T.floor=2;S.floor=1;L.populate(S);const s=S.loot.find(l=>l.k==='stairs'),m=L.mapOf(S);[S.heroes[0].x,S.heroes[0].y]=[s.x,s.y];const c=T.loot.find(l=>l.k==='chest');S.foes=[];S.mode='explore';
        const D=JSON.parse(JSON.stringify(S));L.apply(D,'solo',{t:'descend',h:S.heroes[0].id});if(D.mode!=='explore'||!c)continue;console.log(JSON.stringify(S));break}""")
    await load(pg,json.dumps(f)); assert await box.is_hidden(); await press('#actions .btn'); S=await state(pg); assert S['floor']==2 and [len(h['pick']) for h in S['heroes']]==[3,3]
    said=lambda S,i:node("const h=%s;console.log(JSON.stringify(h.pick.map(u=>[L.UP[u].n,L.upTxt(h,u),L.upGain(u)])))"%json.dumps(S['heroes'][i])); want=await said(S,0)
    assert await box.is_visible() and await pg.text_content('#lvlt')=='Brann has reached level 2'; assert await box.locator('.up b').all_text_contents()==[w[0] for w in want] and await box.locator('.up small').all_text_contents()==[w[1] for w in want]
    assert await pg.evaluate("()=>[...document.querySelectorAll('#lvl button')].every(b=>b.getBoundingClientRect().height>=44)"),'small touch targets'; assert await wide(pg)<=0,'page scrolls sideways'
    b=await box.bounding_box(); assert b['x']>=0 and b['x']+b['width']<=pg.viewport_size['width'] and b['y']>=0 and b['y']+b['height']<=pg.viewport_size['height']; await pg.screenshot(path=f'/tmp/hexdelve-l1_level_{tag}.png')
    # later: nothing is lost, the party list and the side panel keep reminding, and the game goes on
    await press('[data-fk=later]'); assert await box.is_hidden(); assert await pg.locator('#party .badge').count()==2 and await state(pg)==S; await pg.screenshot(path=f'/tmp/hexdelve-l2_later_{tag}.png',full_page=True)
    await load(pg,json.dumps(S)); assert await box.is_hidden() and await pg.locator('#party .badge').count()==2; await press('[data-fk=lvl]'); assert await box.is_visible()
    if touch: await pg.wait_for_timeout(450); await stop(pg); await press(f'[data-fk=up{S["heroes"][0]["pick"][1]}]'); await soon(pg); await pg.evaluate("()=>document.querySelectorAll('#lvl .up')[1].dispatchEvent(new MouseEvent('click',{detail:2,bubbles:true}))"); await tick(pg); k=1
    else:
        await pg.keyboard.press('Escape'); assert await box.is_hidden() and await fk()=='lvl','Escape puts it off and hands the focus back'; await pg.keyboard.press('Enter'); assert await fk()=='lvl' and await box.is_visible()
        await pg.keyboard.press('Tab'); assert await fk()=='up'+S['heroes'][0]['pick'][0]; await pg.keyboard.press('Enter'); k=0
    T=await state(pg); assert T['heroes'][0]['up']==[S['heroes'][0]['pick'][k]] and T['heroes'][0]['pick']==[] and len(T['heroes'][1]['pick'])==3
    assert await pg.text_content('#lvlt')=='Ilsa has reached level 2','the next hero follows'; assert f'{want[k][0]}: {want[k][2]}' in await pg.text_content('#selcard .ups')
    # one hero with two choices in line: a double tap takes one, and after the last, by keys, the focus is on the map
    Q=json.loads(json.dumps(T)); Q['heroes'][1]['pick']=[]; Q['heroes'][0].update(up=[],pick=['tough','power','bash'],due=1,lvl=3); await load(pg,json.dumps(Q)); await press('[data-fk=lvl]'); await pg.wait_for_timeout(450); await stop(pg); await press('[data-fk=uptough]')
    await soon(pg); await pg.evaluate("()=>document.querySelectorAll('#lvl .up')[0].dispatchEvent(new MouseEvent('click',{detail:2,bubbles:true}))"); h=(await state(pg))['heroes'][0]; assert h['up']==['tough'] and len(h['pick'])==3,'a double tap must not take the next choice'; await tick(pg)
    await pg.locator('#lvl .up').first.focus(); await pg.keyboard.press('Enter'); h=(await state(pg))['heroes'][0]; assert len(h['up'])==2 and h['pick']==[] and await box.is_hidden(); assert await fk()=='cv',f'after the last choice by keys the focus is on {await fk()}, not the map'
    await load(pg,json.dumps(T)); await press('[data-fk=lvl]')
    # a fight hides it and says why, an opened chest goes first
    await press('[data-fk=later]'); assert await pg.text_content('[data-fk=lvl]')=='Level up: choose for Ilsa','the way back without picking the hero first'; await press('[data-fk=lvl]'); assert await pg.text_content('#lvlt')=='Ilsa has reached level 2'; await press('[data-fk=later]'); await press('.prow:nth-child(2)'); await press('[data-fk=lvl]'); assert await box.is_visible(); F=json.loads(json.dumps(T)); F['mode']='combat'; F['round']=1; await load(pg,json.dumps(F)); await press('.prow:nth-child(2)'); assert await box.is_hidden() and 'once the fight is over' in await pg.text_content('#selcard') and await pg.locator('[data-fk=lvl]').count()==0
    C=await node("const S=%s,l=S.loot.find(l=>l.k==='chest'),m=L.mapOf(S);S.foes=[];S.seen='1'.repeat(W*H);S.heroes[1].pick=[];const n=L.cellsWithin(l.x,l.y,1).filter(([x,y])=>m.t[I(x,y)]&&L.hd(x,y,l.x,l.y)===1)[0];[S.heroes[0].x,S.heroes[0].y]=n;S.heroes[0].pick=['tough','power','bash'];S.heroes[0].up=[];console.log(JSON.stringify({S,l}))"%json.dumps(T))
    await load(pg,json.dumps(C['S'])); await press('[data-fk=lvl]'); await click_cell(pg,C['l']['x'],C['l']['y']); assert await pg.locator('#find').is_visible() and await box.is_hidden(),'the chest goes first'; await press('#find [data-fk=close]'); assert await box.is_visible(),'then the choice comes back'; await pg.wait_for_timeout(450)
    await press('[data-fk=uppower]'); T=await state(pg); assert T['heroes'][0]['up']==['power'] and await box.is_hidden() and await pg.locator('#party .badge').count()==0
    # gear put on after the roll: Quick shadow takes the cooldown no lower than the trinket already does. It says so, and can still be chosen
    N=json.loads(json.dumps(T)); h=N['heroes'][0]; h.update(cls='rogue',up=[],pick=['step','tough','power'],due=0,lvl=2); h['eq']['trinket']={'id':'q1','slot':'trinket','base':'Charm','rar':1,'ilvl':2,'n':'Ticking Charm','af':[],'st':{'cdr':1}}; N['heroes'][1]['pick']=[]
    await load(pg,json.dumps(N)); await press('[data-fk=lvl]'); assert await box.is_visible() and 'cooldown 1 to 1 round' in await pg.text_content('[data-fk=upstep] small')
    assert await box.locator('.nogain').all_text_contents()==['No gain with the gear worn now.'] and await box.locator('[data-fk=upstep] .nogain').is_visible() and await box.locator('[data-fk=upstep]').is_enabled(),'only the offer that gives nothing says so'
    assert await wide(pg)<=0; await pg.screenshot(path=f'/tmp/hexdelve-l3_nogain_{tag}.png'); await pg.wait_for_timeout(450); await press('[data-fk=upstep]'); assert (await state(pg))['heroes'][0]['up']==['step'] and await box.is_hidden()
# Floors: the name of the theme, a new foe on the card, sickness in the panel, and a rune that costs what the page says
async def themes(pg,touch):
    tag='mobile' if touch else 'desktop'
    for f,(name,kind) in{2:('The fungal caves','puffer'),3:('The forge','imp')}.items():
        D=await node("""const f=%d,kind='%s',S=L.newState('solo','solo');S.solo=true;for(const c of['knight','mage'])L.apply(S,'solo',{t:'add',cls:c,name:c});L.apply(S,'solo',{t:'start'});S.floor=f;let r,n;const far=i=>L.hd(S.heroes[0].x,S.heroes[0].y,i%%W,i/W|0);
          for(let k=1;;k++){S.seed=S.lseed=S.useed=k;L.populate(S);const m=L.mapOf(S);r=S.traps[0];if(r==null)continue;n=L.cellsWithin(r%%W,r/W|0,1).find(([x,y])=>m.t[I(x,y)]&&!S.traps.includes(I(x,y)));if(n)break}
          const m=L.mapOf(S),v=n;S.seen='1'.repeat(W*H);[S.heroes[0].x,S.heroes[0].y]=n;S.mode='combat';S.round=1;S.heroes.forEach(h=>{h.ap=2;h.mp=h.mv});L.ail(S.heroes[0],L.FO[kind].ail,2,3);const c=L.cellsWithin(n[0],n[1],4).find(([x,y])=>m.t[I(x,y)]&&!L.occupied(S,x,y)&&!L.trapAt(S,x,y)&&L.vis(S).has(I(x,y)));
          S.foes=[{id:'f',kind,x:c[0],y:c[1],hp:20,mhp:20,dmg:3,arm:0,awake:true,g:1,st:{}}];console.log(JSON.stringify({S,r:[r%%W,r/W|0],due:L.heroTakes(S.heroes[0],L.runeDmg(S)),say:L.intentTxt(S,S.foes[0]),d:L.FO[kind].d,eff:L.effects(S.heroes[0])[0]}))"""%(f,kind))
        await load(pg,json.dumps(D['S'])); assert await pg.text_content('#gtheme')==name; assert f'{D["due"]} for knight' in await pg.text_content('#hint'); assert D['eff'] in await pg.text_content('#selcard'); e=D['S']['foes'][0]
        await click_cell(pg,e['x'],e['y']); t=await pg.text_content('#foe'); assert D['d'] in t and D['say'] in t,t; await pg.screenshot(path=f'/tmp/hexdelve-f{f}_{tag}.png'); assert await wide(pg)<=0; await pg.keyboard.press('Escape')
        await click_cell(pg,*D['r']); T=await state(pg); h=T['heroes'][0]; assert [h['x'],h['y']]==D['r'] and h['hp']==D['S']['heroes'][0]['hp']-D['due'] and len(T['traps'])==len(D['S']['traps'])-1
look=lambda pg:pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(document.querySelector('#cv').toDataURL()))))")
# The map is drawn from caches. After anything that happens it must look exactly like a page that has just been opened on the same save
async def caches(pg,fresh):
    S=await fight(); await load(pg,json.dumps(S)); f=S['foes'][0]; seen=set()
    async def hover(p,x,y): await p.evaluate("""([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);c.dispatchEvent(new MouseEvent('mousemove',{clientX:r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,clientY:r.top+.9*s+s+1.5*s*y,bubbles:true}))}""",[x,y])
    async def same(what,hero,skill=None,at=None):
        await load(fresh,json.dumps(await state(pg))); await fresh.locator('.prow').nth(hero).click(); await anew(fresh)# Firefox scrolls each target to the middle, so the next click lands on nearly the same spot and counts as a double tap
        if skill: await fresh.click(f'[data-fk=sk{skill}]')
        for p in(pg,fresh): await hover(p,*(at or(0,0)))
        want=await look(fresh); e=time.time()+15
        while(a:=await look(pg))!=want and time.time()<e: await asyncio.sleep(.1)# floating numbers are on the way out
        assert a==want,'the map is out of date after '+what; assert a not in seen,what+' must change the picture'; seen.add(a)
    c=await node("const S=%s,h=S.heroes[0],P=L.paths(S,h),k=P.d.findIndex((d,i)=>d===2&&L.canEnd(S,i%%W,i/W|0,h));console.log(JSON.stringify([k%%W,k/W|0]))"%json.dumps(S))
    await same('loading',0); await same('pointing at a hex',0,at=c); await pg.click('[data-fk=skstrike]'); await same('picking a skill',0,'strike'); await click_cell(pg,f['x'],f['y']); await same('a strike',0); await same('pointing at a foe',0,at=[f['x'],f['y']]); await pg.click('[data-fk=skbash]'); await click_cell(pg,f['x'],f['y']); await same('a stun',0); await click_cell(pg,*c); await same('a walk',0); await pg.locator('.prow').nth(1).click(); await same('picking another hero',1)
    # nothing is painted in a hidden tab, and everything is there when it comes back
    a=await look(pg); await pg.evaluate("()=>{Object.defineProperty(document,'hidden',{get:()=>window.away,configurable:true});window.away=true}"); await pg.keyboard.press('1'); await pg.wait_for_timeout(100); assert a==await look(pg),'painted while hidden'
    await pg.evaluate("()=>{window.away=false;document.dispatchEvent(new Event('visibilitychange'))}"); assert a!=await look(pg),'not painted on return'
# The foe card: by mouse, tap and key, what it says, where it lies, and how it goes away. The goblin of fight() is an elite here and more foes stand around the map
async def foes():
    return await node("""const S=%s,m=L.mapOf(S),f=S.foes[0];Object.assign(f,{el:'explosive',hp:20,dmg:5,st:{vuln:2,root:2}});const v=L.vis(S),free=[...v].filter(i=>m.t[i]&&!L.occupied(S,i%%W,i/W|0)).sort((a,b)=>a-b);
      [free[0],free[free.length-1]].forEach((i,k)=>S.foes.push({id:'g'+k,kind:'brute',x:i%%W,y:i/W|0,hp:30,mhp:40,dmg:6,arm:3,awake:true,g:1,st:{poison:3,pd:3,stun:1},...(k?{el:'armored'}:{})}));console.log(JSON.stringify({S,say:S.foes.map(f=>[L.foeName(f),L.intentTxt(S,f)]),pre:L.previewTxt(S,S.heroes[0],'strike',f)}))"""%json.dumps(await fight()))
async def inspector(pg,touch):
    tag='mobile' if touch else 'desktop'; F=await foes(); S=F['S']; f,far=S['foes'][0],S['foes'][2]; await load(pg,json.dumps(S)); await pg.evaluate("scrollTo(0,0)"); card=pg.locator('#foe'); shut=card.is_hidden
    async def spot(u): return await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y,s]}",[u['x'],u['y']])
    async def at(u): x,y,_=await spot(u); await (pg.touchscreen.tap(x,y) if touch else pg.mouse.move(x,y)); await settle(pg)
    async def poke(u): x,y,_=await spot(u); await (pg.touchscreen.tap(x,y) if touch else pg.mouse.click(x,y)); await settle(pg)
    box=lambda:pg.evaluate("()=>['#cv','.hint','.side'].map(q=>{const r=document.querySelector(q).getBoundingClientRect();return[r.top,r.left,r.width,r.height]})"); still=await box(); assert await shut(); free=[]
    for k,u in enumerate(S['foes']):
        await at(u); text=await card.text_content(); assert await card.is_visible() and F['say'][k][0] in text and F['say'][k][1] in text,text; x,y,s=await spot(u)
        c=await pg.evaluate("()=>{const r=document.querySelector('#foe').getBoundingClientRect(),h=document.querySelector('.hint').getBoundingClientRect(),m=document.querySelector('#mapw').getBoundingClientRect();return[r.left,r.top,r.right,r.bottom,h.top,m.left,m.right,m.top]}")
        assert c[2]<x-s*.9 or c[0]>x+s*.9 or c[3]<y-s or c[1]>y+s,f'the card covers its foe: {c} {x} {y}'; assert c[3]<=c[4] and c[0]>=c[5] and c[2]<=c[6] and c[1]>=c[7],f'the card leaves the map or covers the hint: {c}'; assert await box()==still,'the card must not move anything'
        await pg.screenshot(path=f'/tmp/hexdelve-s8_card{k}_{tag}.png')
        # on a phone, when the card fits above and below its foe, it takes the side away from the chosen hero
        tall=c[3]-c[1]; r=s*1.1+8
        if touch and y-r-max(c[7],0)-8>=tall and c[4]-8-y-r>=tall: free.append(k); assert (c[3]<y)==(S['heroes'][0]['y']>=u['y']),f'the card lies over the chosen hero: {c} {y}'
        if touch: b=await pg.locator('#foex').bounding_box(); assert b['width']>=44 and b['height']>=44; await pg.tap('#foex'); assert await shut(),'× must close the card'
    assert await wide(pg)<=0
    if touch:
        if not free: print('note: the card fitted on both sides of no foe, so the side it takes was not checked')
        await poke(f); await pg.wait_for_timeout(450); await poke(f); assert await shut(),'a second tap closes it'; await pg.wait_for_timeout(450); await poke(f); await pg.tap('#foeb'); assert await shut(),'a tap on the card closes it'
        await pg.wait_for_timeout(450); await poke(f); await click_cell(pg,0,0); assert await shut(),'a tap on nothing closes it'
        # look first, then pick the skill: the card foretells the blow. The next tap strikes
        await poke(f); await pg.tap('[data-fk=skstrike]'); assert F['pre'] in await card.text_content(); await pg.evaluate("scrollTo(0,0)"); await settle(pg); await pg.screenshot(path='/tmp/hexdelve-s9_blow_mobile.png')
        await load(pg,json.dumps(S)); await pg.tap('[data-fk=skstrike]'); await pg.evaluate("scrollTo(0,0)")
    else:
        await pg.mouse.move(5,5); assert await shut(),'gone when the mouse leaves'; await poke(f); await pg.mouse.move(5,5); await settle(pg); assert await card.is_visible(),'a click keeps it'; await pg.click('#foex'); assert await shut()
        await poke(f); await pg.mouse.move(5,5); await pg.keyboard.press('Escape'); assert await shut()
        names=set()
        for _ in S['foes']: await pg.keyboard.press('f'); assert await card.is_visible(); names.add(await pg.text_content('#foet'))
        assert names=={n for n,_ in F['say']},names; await pg.keyboard.press('F'); assert await pg.text_content('#foet')==F['say'][0][0],'nearest first, then round again'; await pg.keyboard.press('Escape'); assert await shut()
        await pg.keyboard.press('1'); await at(far); assert 'can’t reach it' in await card.text_content(); await at(f); assert F['pre'] in await card.text_content(); await pg.screenshot(path='/tmp/hexdelve-s9_blow_desktop.png')
    dealt=int(F['pre'].split(' damage')[0].split()[-1]); await poke(f); T=await state(pg); assert T['foes'][0]['hp']==20-dealt and T['heroes'][0]['ap']==1,'one click strikes, for what the card said'
    await pg.keyboard.press('Escape'); await pg.evaluate("()=>document.querySelector('[data-fk=skhold]').click()"); assert 'Guarding: +2 armor' in await pg.text_content('#selcard') and 'Taunting' in await pg.text_content('#selcard')
# Forced colours: bars and owner dots still show, and what is picked looks picked
async def forced(pg):
    await pg.emulate_media(forced_colors='active'); css=lambda q,k:pg.evaluate("([q,k])=>[...document.querySelectorAll(q)].map(e=>getComputedStyle(e)[k])",[q,k]); on=lambda q:css(q,'outlineStyle')
    await pg.click('#solo'); await pg.click('.cls[data-k=mage]'); assert await on('.cls[aria-pressed=true]')==['solid'] and set(await on('.cls[aria-pressed=false]'))=={'none'},'the chosen class'
    await load(pg,json.dumps(await fight())); await pg.click('[data-fk=skstrike]'); assert await on('.side [aria-pressed=true]')==['solid']*2 and set(await on('.side [aria-pressed=false]'))=={'none'},'the picked skill and the chosen hero'
    a,b=set(await css('.hpb','backgroundColor')),set(await css('.hpb i','backgroundColor')); assert a=={'rgb(23, 18, 43)'} and b=={'rgb(79, 209, 197)'},f'health bars: {a} {b}'; assert {'rgba(0, 0, 0, 0)','rgb(255, 255, 255)','rgb(0, 0, 0)'}.isdisjoint(await css('.prow>i','backgroundColor')),'owner dots'; await pg.screenshot(path='/tmp/hexdelve-h1_forced.png')
    await pg.focus('[data-fk=skstrike]'); await pg.keyboard.press('Shift'); assert await pg.evaluate("()=>document.activeElement.matches(':focus-visible')") and await on('[data-fk=skstrike]')==['double'],'picked and focused at once'
# Two players: what the other one does cancels the question, and the answer still goes through the lease
async def online(pg):
    S=await fight(True); none=lambda:pg.locator('#quit *').count(); get=lambda:pg.evaluate("window.__get('g/abcde')"); put=lambda:pg.evaluate("s=>window.__set('g/abcde',s)",S); await put(); await pg.evaluate("location.hash='party-abcde'")
    await pg.click('[data-fk=end]'); assert await none()==0,'a run with others can’t be given up'; assert await pg.text_content('#endq')=='Brann still has 2 AP. End turn anyway?','only my own heroes count'
    S['rev']+=1; S['heroes'][1]['ap']=1; await put(); await settle(pg); assert await pg.locator('#endq').count()==1 and await pg.evaluate("()=>document.activeElement.dataset.fk")=='endno','an update from the other player keeps the question and the focus'
    S['rev']+=1; S['round']=2; await put(); await settle(pg); assert await pg.locator('#endq').count()==0,'a new round cancels the question'
    S['rev']+=1; S['round']=1; await put(); await settle(pg); await pg.click('[data-fk=end]'); await pg.wait_for_timeout(450); await pg.click('[data-fk=endyes]')
    async def has(f): return f(await get())
    await until(lambda:has(lambda d:d['ready']),'the end of my turn is saved'); await settle(pg); d=await get(); assert d['ready']=={'me':True} and d['round']==1 and d['rev']==S['rev']+1; assert 'Waiting for 1 more player' in await pg.text_content('#turnbox')
    # the other player leads the way down: my choice opens, theirs is theirs, and what they do leaves my panel and focus alone
    S=d; S['mode']='explore'; S['round']=0; S['ready']={}; S['foes']=[]; S['rev']+=1; await put(); await settle(pg); box=pg.locator('#lvl'); assert await box.is_hidden()
    for h,p in zip(S['heroes'],(['tough','bash','power'],['mend','move','crit'],['stab','armor','leech'])): h.update(lvl=2,pick=p,up=[],due=0,down=False,hp=max(h['hp'],5),ap=0)
    S['rev']+=1; await put(); await settle(pg); assert await pg.text_content('#lvlt')=='Brann has reached level 2' and '1 more choice' in await box.text_content(); await pg.keyboard.press('Tab'); fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk"); assert await fk()=='uptough'
    S['rev']+=1; S['heroes'][1].update(pick=[],up=['mend']); await put(); await settle(pg); assert await box.is_visible() and await fk()=='uptough' and await pg.locator('#party .badge').count()==2
    await pg.keyboard.press('Enter'); await until(lambda:has(lambda d:d['heroes'][0]['up']),'my choice is saved'); await settle(pg); d=await get(); assert d['heroes'][0]['up']==['tough'] and d['heroes'][1]['up']==['mend'] and await pg.text_content('#lvlt')=='Sly has reached level 2'
inert=lambda pg:pg.evaluate("()=>document.querySelector('claude-header').inert")
# Nothing but the keyboard, from the home page into a run and through a fight, with what a screen reader hears on the way
async def keys(pg,phone):
    K=pg.keyboard; at=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id"); shown=lambda:pg.evaluate("()=>document.querySelector('#mapw').classList.contains('kb')"); cur=None
    async def said(q='hex'): return await pg.evaluate("q=>new Promise(r=>setTimeout(()=>r(document.querySelector('#say'+q).textContent.trim()),180))",q)# the page speaks 150 ms after the last change. A longer timer in the same page always fires later
    async def tab(want,back=False):
        for _ in range(60):
            if await pg.evaluate("q=>document.activeElement.matches(q)",want): return
            await K.press('Shift+Tab' if back else 'Tab')
        raise AssertionError('Tab never reaches '+want)
    async def to(x,y):
        nonlocal cur
        for n,(a,b) in((y-cur[1],('ArrowUp','ArrowDown')),(x-cur[0],('ArrowLeft','ArrowRight'))):
            for _ in range(abs(n)): await K.press(b if n>0 else a)
        cur=[x,y]
    async def titles():
        L=await pg.evaluate("()=>[...document.querySelectorAll('h1,h2,h3,h4')].filter(h=>h.offsetParent&&!h.closest('.over')).map(h=>+h.tagName[1])"); assert L[0]==1 and L.count(1)==1 and all(b<=a+1 for a,b in zip(L,L[1:])),f'headings out of order: {L}'
    async def fresh(S): await pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",json.dumps(S)); await pg.goto('about:blank'); await pg.goto(PAGE); await settle(pg); await tab('#solo'); await K.press('Enter')
    assert await pg.evaluate("()=>{const c=document.querySelector('#pv');return c.getAttribute('role')==='img'&&!!c.getAttribute('aria-label')}"); await titles()
    await tab('#solo'); await K.press('Enter'); assert await at()=='hname','the focus follows into the party room'; await titles()
    for name,c in(('Nef12','knight'),('Ilsa','mage')): await tab('#hname',True); await K.type(name); await tab(f'.cls[data-k={c}]'); await K.press('Space'); await tab('#addb'); await K.press('Enter')
    t=await said('log'); assert t.endswith('2 of 6 heroes in the party.'),t; await tab('.hc:nth-child(2) .x',True); await K.press('Enter'); assert await at()=='hname','the focus is not lost with the button'; await K.type('Ilsa'); await K.press('Enter')
    await tab('#startb'); await K.press('Enter'); S=await state(pg); h=S['heroes'][0]; cur=[h['x'],h['y']]; assert S['phase']=='play' and await at()=='cv' and await shown(); await titles()
    assert (await said())=='Nef12, knight, 38 of 38 HP, chosen.' and 'The party descends' in await said('log'),await said()
    # walk. Up and down go straight, and nothing scrolls the page on a wide screen
    f=await node("const S=%s,h=S.heroes[0],P=L.paths(S,h);let b=0;P.d.forEach((d,i)=>{if(d>P.d[b]&&d<4&&L.canEnd(S,i%%W,i/W|0,h)){const T=JSON.parse(JSON.stringify(S));L.apply(T,'solo',{t:'move',h:h.id,x:i%%W,y:i/W|0});if(T.mode==='explore')b=i}});const v=L.vis(S),u=S.foes.find(f=>S.seen[I(f.x,f.y)]!=='1');console.log(JSON.stringify({c:[b%%W,b/W|0],d:P.d[b],u:[u.x,u.y]}))"%json.dumps(S))
    y0=await pg.evaluate('scrollY'); await to(*f['u']); assert await said()=='Unseen.' and await pg.locator('#foe').is_hidden(),'an unseen hex must give nothing away'
    if phone: # the cursor stays in sight on a small screen
        assert await seen(pg,*f['u']),'the cursor is out of sight'
        assert await wide(pg)<=0
    else: assert await pg.evaluate('scrollY')==y0,'arrows must not scroll the page'
    await pg.screenshot(path=f'/tmp/hexdelve-k1_{"mobile" if phone else "desktop"}.png'); await K.press('Home'); cur=[h['x'],h['y']]
    await to(*f['c']); n=f['d']; assert await said()==f'Floor. Can be reached in {n} step{"s" if n>1 else ""}.',await said(); await K.press('Enter'); h=(await state(pg))['heroes'][0]; assert [h['x'],h['y']]==f['c'],'Enter walks there'; assert 'chosen' in await said()
    # a fight: more things to look at, one of them a foe on a hex that was seen once but is out of sight
    S=await node("""const S=%s,m=L.mapOf(S),v=L.vis(S);const free=[...v].filter(i=>m.t[i]&&!S.heroes.some(h=>h.x===i%%W&&h.y===(i/W|0))&&!L.occupied(S,i%%W,i/W|0)),far=m.t.findIndex((t,i)=>t&&!v.has(i)),g=free.pop(),c=free.pop(),r=free.pop(),wall=[...v].find(i=>!m.t[i]);
      S.foes.push({id:'far',kind:'brute',x:far%%W,y:far/W|0,hp:30,mhp:30,dmg:1,arm:0,awake:false,g:2,st:{}},{id:'g',kind:'bat',el:'fast',x:g%%W,y:g/W|0,hp:9,mhp:12,dmg:1,arm:0,awake:true,g:1,st:{root:2}});S.loot=[{k:'chest',x:c%%W,y:c/W|0}];S.traps=[r];S.tf=S.seed+':'+S.floor;S.vault=S.haven=-1;
      console.log(JSON.stringify({S,far,g,c,r,wall,pre:L.previewTxt(S,S.heroes[0],'strike',S.foes[0]),hurt:L.heroTakes(S.heroes[0],L.runeDmg(S))}))"""%json.dumps(await fight())); D=S; S=D['S']; await fresh(S); h=S['heroes'][0]; cur=[h['x'],h['y']]; xy=lambda i:(i%26,i//26)
    assert await at()=='cv' and await said()=='Brann, knight, 38 of 38 HP, chosen.'
    await to(*xy(D['far'])); t=await said(); assert t.startswith('Floor. Out of sight now.') and 'rute' not in t and await pg.locator('#foe').is_hidden(),t
    await to(*xy(D['g'])); t=await said(); assert t.startswith('Fast cave bat, elite, 9 of 12 HP. Rooted: can’t move for 2 turns.') and 'hex' in t,t; assert await pg.locator('#foe').is_visible(),'the card follows the cursor'
    await to(*xy(D['c'])); t=await said(); assert t.startswith('Chest.') and 'each' in t,t
    await to(*xy(D['r'])); t=await said(); assert f'Glowing rune, {D["hurt"]} damage to Brann.' in t,t
    await to(*xy(D['wall'])); assert await said()=='Wall.'
    await K.press('Control+1'); assert await pg.locator('[data-fk=skstrike]').get_attribute('aria-pressed')=='false','Ctrl+1 belongs to the browser'
    # pick by key, hit, and what is left
    await K.press('1'); t=await said(); assert await at()=='cv' and t=='Strike picked. Goblin, 90 of 90 HP. In range for Strike. '+D['pre'],t; await pg.screenshot(path=f'/tmp/hexdelve-k2_{"mobile" if phone else "desktop"}.png')
    await K.press('Enter'); assert (await state(pg))['foes'][0]['hp']==83; assert 'Brann uses Strike.' in await said('log') and '83 of 90 HP' in await said(); log=await said('log')
    await K.press('2'); await K.press('Escape'); t=await said(); assert t.startswith('Shield bash put away. Goblin') and await said('log')==log,t
    # by button, then the next hero, whose heal goes to the fallen first
    await tab('[data-fk=skbash]'); await K.press('Enter'); assert await at()=='cv' and 'Shield bash picked. Goblin' in await said(); await K.press('Escape'); await K.press('n'); t=await said(); assert t=='Tove, cleric, 30 of 30 HP, chosen.',t
    await K.press('2'); t=await said(); assert t.startswith('Mend picked. Sly, rogue, fallen.'),t; await K.press('n'); assert 'Sly' not in await said(),'N goes on to the next target'; await K.press('Escape')
    # party rows and the key list
    await tab('.prow'); assert await pg.evaluate("()=>document.activeElement.getAttribute('aria-label')")=='Brann, knight, 38 of 38 HP, 1 AP'; i=await at(); await K.press('Enter'); assert await at()==i and await pg.locator('.prow').first.get_attribute('aria-pressed')=='true' and await pg.evaluate("()=>{const r=document.activeElement.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}"),'the focus stays on the row, and the row on screen'
    await K.press('?'); assert await pg.locator('#keys dl').is_visible() and await pg.evaluate("()=>document.activeElement.parentNode.id")=='keys' and await wide(pg)<=0; await pg.screenshot(path=f'/tmp/hexdelve-k3_{"mobile" if phone else "desktop"}.png'); await K.press('?'); assert await pg.locator('#keys dl').is_hidden() and await at()=='cv'
    # end the turn
    await K.press('e'); assert await at()=='end'; await K.press('Enter'); assert await at()=='endno'; await pg.wait_for_timeout(450); await K.press('Shift+Tab'); was=await state(pg); await K.press('Enter'); T=await state(pg); assert T['round']==2; t=await said('log'); assert 'Round 2. Your move.' in t and 'uses Strike' not in t and len(t)<380,t
    hurt=' '.join(f'{b["name"]} {b["hp"]} of {b["mhp"]} HP.' for a,b in zip(was['heroes'],T['heroes']) if b['hp']<a['hp']); assert hurt and t.endswith(' '+hurt),f'{hurt} must be heard: {t}'; assert await said()=='','what was said of a hex before the blow'
    # a click or a tap shows no cursor, the next key does, from there
    f=S['foes'][0]; b=await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv');c.scrollIntoView({block:'center'});document.querySelector('#mapw').scrollTo(0,0);const r=c.getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y]}",[h['x'],h['y']])
    await (pg.touchscreen.tap(*b) if phone else pg.mouse.click(*b)); assert await at()=='cv' and not await shown(),'a click must not show the cursor'; old=await said(); await K.press('ArrowRight'); assert await shown() and await said()!=old
    # numbers stand still when motion is unwelcome, and go away after 1.3 s. The blow and both pictures happen inside the page. Should the machine still be too slow to look twice at one number, the blow is struck again
    await pg.emulate_media(reduced_motion='reduce'); T=await state(pg); T['heroes'][0]['ap']=2
    for _ in range(3):
        await fresh(T); await K.press('1')
        a,b,ms=await pg.evaluate("()=>new Promise(r=>{const c=document.querySelector('#cv'),shot=f=>setTimeout(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>f(c.toDataURL()))),150),t0=performance.now();c.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));shot(a=>shot(b=>r([a,b,performance.now()-t0])))})")
        if ms<1250: break
    else: raise AssertionError(f'three blows, and never two pictures in time: {ms:.0f} ms')
    assert a==b,'numbers must not move'; await pg.wait_for_timeout(1300); assert a!=await look(pg),'and then go away'
    # a fight that ends with the turn leaves no button, so the map has the keyboard. So it does when a foe card is closed by its own button
    W=await fight(); W['foes'][0].update(hp=1,st={'poison':3,'pd':3}); [h.update(ap=0) for h in W['heroes']]; await fresh(W); assert 'HP.' not in await said('log'),'a run just opened has no news'; await K.press('e'); await K.press('Enter'); assert (await state(pg))['mode']=='explore' and await at()=='cv' and await shown(),await at()
    await fresh(await fight()); await K.press('f'); await K.press('Enter'); await tab('#foex'); await K.press('Enter'); assert await pg.locator('#foe').is_hidden() and await at()=='cv',await at()
    # the last blow: the focus goes to the button, and the key held down does not press it
    W=await fight(); W['foes'][0].update(kind='warden',hp=1); await fresh(W); await K.press('1'); await K.down('Enter'); await K.down('Enter'); assert (await state(pg))['phase']=='won' and await at()=='ovb'; await K.up('Enter'); await pg.screenshot(path=f'/tmp/hexdelve-k4_{"mobile" if phone else "desktop"}.png')
    for k in('Tab','Tab','Shift+Tab','Shift+Tab'): await K.press(k); assert not await pg.evaluate("()=>!!document.activeElement.closest('claude-header')"),'nothing under the end screen may take the keyboard'
    await pg.focus('#ovb'); await K.press('Enter'); assert (await state(pg))['phase']=='lobby' and await at()=='hname' and not await inert(pg)
# What the keyboard layer must not do: lose a mouse player's card, turn another player's move into a step, or take typing for shortcuts
async def manners(desk,pg):
    F=await foes(); S=F['S']; f=S['foes'][0]; await load(desk,json.dumps(S)); await desk.evaluate("scrollTo(0,0)"); await desk.click('[data-fk=skstrike]')
    x,y=await desk.evaluate("([x,y])=>{const r=document.querySelector('#cv').getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y]}",[f['x'],f['y']]); await desk.mouse.click(x,y); await settle(desk)
    hp=(await state(desk))['foes'][0]['hp']; assert hp<f['hp'] and await desk.locator('#foe').is_visible() and f'HP {hp}/' in await desk.text_content('#foe'),'a mouse player keeps the card after a blow'
    S['phase']='won'; await load(desk,json.dumps(S)); await desk.evaluate("location.hash=''"); await desk.click('#solo'); assert await desk.evaluate("()=>document.activeElement.id")=='ovb' and await inert(desk),'the end screen takes the focus again'; await desk.evaluate("location.hash=''"); await settle(desk); assert not await inert(desk),'the header must come back'
    W=await fight(); await load(desk,json.dumps(W)); await desk.click('.brand'); await settle(desk); assert await desk.locator('#home').is_visible()
    for k in'?3n': await desk.keyboard.press(k); await settle(desk); assert await state(desk)==W and await desk.locator('#home').is_visible(),k+' must not reach the run behind the start page'
    on=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id"); put=lambda T:pg.evaluate("s=>window.__set('g/abcde',s)",T); rev=0
    async def push(T,**o): nonlocal rev; rev+=1; T={**json.loads(json.dumps(T)),**o,'rev':rev}; await put(T); await settle(pg)
    W=await fight(True); W['bag']=[{'id':'b1','slot':'armor','base':'Scale Mail','rar':0,'ilvl':1,'n':'Scale Mail','af':[],'st':{'arm':1}}]; at=[W['heroes'][0]['x'],W['heroes'][0]['y']]; where=lambda:pg.evaluate("()=>{const h=window.__get('g/abcde').heroes[0];return[h.x,h.y]}")
    for key in('ArrowLeft','ArrowRight','ArrowUp','ArrowDown'):
        await push(W,mode='explore',round=0,foes=[]); await pg.evaluate("location.hash='party-abcde'"); await pg.wait_for_selector('[data-fk=eqb1]'); await settle(pg); await pg.keyboard.press('Tab'); await pg.focus('#cv'); await pg.keyboard.press('Home'); await pg.keyboard.press(key); await pg.focus('[data-fk=eqb1]')
        await push(W); assert await on()=='cv'; await pg.keyboard.press('Enter'); await pg.wait_for_timeout(150); assert await where()==at,'an Enter meant for a button that just went must not move the hero'
    await push(W,phase='lobby',foes=[],mode='explore'); await pg.focus('#hname'); await pg.keyboard.type('Ma'); await push(W); await pg.keyboard.type('e1f'); assert await on()=='cv' and await pg.locator('#actions [aria-pressed=true]').count()==0,'the rest of a name is no shortcut'
# A move of somebody else builds the panels anew. A press that was under way still counts, once, if the button means the same. The focus stays, and an upgrade that comes back is not taken by a click meant for what was there before
async def midway(pg,phone,viewer):
    S=None; get=lambda p:p.evaluate("window.__get('g/abcde')"); calm=dict(mode='explore',round=0,foes=[])
    async def push(p,**o): nonlocal S; S={**(await get(p) or S),**o}; S['rev']+=1; await p.evaluate("s=>window.__set('g/abcde',s)",S); await settle(p)
    async def enter(p,T): nonlocal S; S=T; await push(p); await p.evaluate("location.hash='party-abcde'"); await p.wait_for_selector('.prow'); await settle(p); await stop(p)
    W=await fight(True); W['bag']=[{'id':'b1','slot':'armor','base':'Scale Mail','rar':0,'ilvl':1,'n':'Scale Mail','af':[],'st':{'arm':1}}]
    for p in(pg,phone):
        await enter(p,W); cdp=await p.context.new_cdp_session(p); touch=lambda t,*a:cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':x,'y':y} for x,y in a]})
        async def press(q,off=0,end='touchEnd',**o):# off: let go that far below. A second goes by meanwhile
            await later(p); await p.evaluate("q=>document.querySelector(q).scrollIntoView({block:'center'})",q); b=await p.locator(q).bounding_box(); x,y=b['x']+20,b['y']+b['height']/2
            if p is pg: await p.mouse.move(x,y); await p.mouse.down()
            else: await touch('touchStart',(x,y))
            await push(p,**o); await later(p); await later(p)
            if p is pg: await p.mouse.move(x,y+off); await p.mouse.up()
            else:
                if off: await touch('touchMove',(x,y+off))
                await touch(end)
            await p.wait_for_timeout(60)
        on=lambda q:p.locator(q).get_attribute('aria-pressed'); one,two,hit='.prow:nth-child(1)','.prow:nth-child(2)','[data-fk=skstrike]'
        await press(hit); assert await on(hit)=='true','a press on a skill'; await press(hit); assert await on(hit)=='false','and one that puts it away'
        await press(two,off=90); assert await on(two)=='false','let go elsewhere'
        if p is phone: await press(two,end='touchCancel'); assert await on(two)=='false','a press that became a scroll'
        await press(two,heroes=[{**h,'ap':1} for h in W['heroes']]); assert await on(two)=='true','a press on a party row, which now says something else'; await press(one); assert await on(one)=='true'
        await press('[data-fk=end]'); assert await p.locator('#endq').count()==1,'a press on End turn'; await p.keyboard.press('Escape')
        # what can't be pressed any more, or means something else by now, is left alone
        await push(p,**calm); await press('[data-fk=eqb1]',mode='combat',round=1,foes=W['foes']); assert len((await get(p))['bag'])==1,'a button that is disabled now'
        await push(p,**calm); await later(p); await p.click('[data-fk=drb1]'); assert await p.text_content('[data-fk=drb1]')=='Tap again to drop'; await press('[data-fk=drb1]'); assert await p.text_content('[data-fk=drb1]')=='Drop' and len((await get(p))['bag'])==1,'a yes to a question that is gone'
        H=[{**h,'lvl':2,'pick':k,'up':[],'due':0,'down':False,'hp':9,'st':{}} for h,k in zip(W['heroes'],(['tough','bash','power'],[],['tough','armor','leech']))]; ups=lambda:p.evaluate("()=>window.__get('g/abcde').heroes.map(h=>h.up)")
        await push(p,heroes=H); assert await p.text_content('#lvlt')=='Brann has reached level 2'; await press('[data-fk=uptough]',heroes=[{**H[0],'pick':[],'up':['tough']},*H[1:]]); assert await p.text_content('#lvlt')=='Sly has reached level 2' and await ups()==[['tough'],[],[]],'the same upgrade, but for another hero'
        # the choice goes with a fight and comes back with its end
        await push(p,mode='combat',round=1,foes=W['foes']); assert await p.locator('#lvl').is_hidden(); await later(p); await push(p,**calm); b=await p.locator('[data-fk=uptough]').bounding_box(); xy=b['x']+20,b['y']+20; tap=lambda:p.mouse.click(*xy) if p is pg else p.touchscreen.tap(*xy)
        await tap(); await p.wait_for_timeout(60); assert await ups()==[['tough'],[],[]],'a click as the choice comes back must not take it'; await press('[data-fk=uptough]')
        async def took(): return (await ups())[2]==['tough']
        await until(took,'a press on it does')
    # by keyboard in the dialog of a chest
    f=await save(geared=True); C=f['S']; c=f['c']; del C['solo']; C.update(code='abcde',rev=1); [h.update(owner=o) for h,o in zip(C['heroes'],('me','you'))]; await pg.evaluate("location.hash=''"); await pg.evaluate("()=>window.__set('g/abcde',null)"); await enter(pg,C); await later(pg); await click_cell(pg,c['x'],c['y']); await pg.wait_for_selector('#find:not([hidden])'); await settle(pg)
    fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id"); await pg.focus('#find [data-fk=close]'); await push(pg); assert await fk()=='close',await fk()
    # a long turn of the foes against six heroes with long names: who fell and how the others are is heard, however much else there was
    six=[{**W['heroes'][0],'id':f'h{k}','name':f'{n:x<16}','down':False,'hp':99,'mhp':120} for k,n in enumerate('ABCDEF')]; hits=[{'t':f'Goblin brute hits {h["name"]}, {six[0]["name"]}.','k':''} for h in six]; end={'t':'Round 2. Your move.','k':''}; heard=lambda:viewer.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#saylog').textContent.trim()),180))")
    await enter(viewer,{**W,'heroes':six}); assert await heard()=='','a party just opened has no news'; await push(viewer,round=2,log=[{'t':six[5]['name']+' falls!','k':'bad'},*hits,end],heroes=[*[{**h,'hp':98} for h in six[:5]],{**six[5],'hp':0,'down':True}]); t=await heard(); assert t.endswith(f'{six[5]["name"]} falls! '+' '.join(f'{h["name"]} 98 of 120 HP.' for h in six[:5])) and 'earlier lines' in t and len(t)<380,t
    # read-only: the end screen leads home
    await push(viewer,phase='won'); await later(viewer); assert await viewer.text_content('#ovb')=='Back to start'; await viewer.click('#ovb'); await settle(viewer); assert await viewer.locator('#home').is_visible() and await viewer.locator('#over').is_hidden() and not await inert(viewer)
# The map covers its canvas to the last device pixel, so painting it again and again leaves every pixel as the first paint did
async def edges(open_):# sizes at which the last rows really ended inside a pixel, one for each ratio
    S=json.dumps(await fight())
    for w,r in((1280,1),(1320,1.25),(1111,1.5),(1280,2),(375,3)):
        pg=await open_(viewport={'width':w,'height':800},device_scale_factor=r); await load(pg,S)
        # A map that is sized anew starts on an empty canvas. The page paints it at once, and as its observer is the older one, ours then sees the first paint. Twenty more follow
        d=await pg.evaluate("""async()=>{const c=document.querySelector('#cv'),box=document.querySelector('#mapw'),frame=()=>new Promise(r=>requestAnimationFrame(r)),px=()=>new Uint32Array(c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer);
          box.style.width=box.clientWidth-40+'px';const a=await new Promise(r=>new ResizeObserver((_,o)=>{o.disconnect();r(px())}).observe(box));
          for(let i=0;i<20;i++){document.dispatchEvent(new Event('visibilitychange'));await frame();await frame()}
          const b=px(),rows={};let thin=0;for(let i=0;i<b.length;i++){if(b[i]>>>24<255)thin++;if(b[i]!==a[i]){const y=i/c.width|0;rows[y]=(rows[y]||0)+1}}return{size:[c.width,c.height],changed:rows,thin}}""")
        assert not d['changed'],f'painting again changes the map at width {w}, ratio {r}: {d}'; assert d['thin']==0,f'see-through pixels at width {w}, ratio {r}: {d}'; await pg.context.close()
async def narrow(phone):
    for id in('home','lobby'):
        await phone.evaluate("()=>localStorage.clear()"); await phone.goto(PAGE); await settle(phone)
        if id=='lobby': await phone.tap('#solo'); await phone.tap('#addb')
        assert await phone.locator('#'+id).is_visible() and await wide(phone)<=0,id+' scrolls sideways at 375px'; c=await contrast(phone,f'#{id} input'); assert c>=4.5,f'placeholder in {id}: {c:.2f}'; await phone.screenshot(path=f'/tmp/hexdelve-s7_{id}_mobile.png',full_page=True)
# The map box shows the chosen hero by itself, and leaves the map alone while the player looks around. Two heroes at either end of a floor without foes, one of them beside the stairs, and a floor 2 that starts at the other end
async def ends(other=False):
    return await node("""const other=%s,S=L.newState('solo','solo');S.solo=true;for(const c of['knight','mage'])L.apply(S,'solo',{t:'add',cls:c,name:c});L.apply(S,'solo',{t:'start'});
      for(let k=1;;k++){S.seed=S.lseed=S.useed=k;S.floor=2;L.populate(S);const r=L.getMap(k,2).rooms[0];S.floor=1;L.populate(S);const m=L.mapOf(S),s=S.loot.find(l=>l.k==='stairs'),a=m.rooms[0];if(s.x<19||r.x>6||a.x>6)continue;S.foes=[];S.traps=[];S.loot=[s];S.mode='explore';S.round=0;S.seen='1'.repeat(W*H);S.log=[];
        const T=JSON.parse(JSON.stringify(S));L.apply(T,'solo',{t:'descend',h:S.heroes[0].id});if(T.mode!=='explore')continue;const n=L.cellsWithin(s.x,s.y,1).find(([x,y])=>m.t[I(x,y)]&&L.hd(x,y,s.x,s.y)===1),A=S.heroes[1],f=a.cells[0];[S.heroes[0].x,S.heroes[0].y]=n;[A.x,A.y]=f;
        S.heroes[0].eq.armor=L.genItem(L.rng(5),1,{id:'w',slot:'armor',min:1});if(other){delete S.solo;S.code='abcde';S.rev=1;S.heroes.forEach((h,i)=>h.owner=i?'you':'me')}
        console.log(JSON.stringify({S,s:[s.x,s.y],a:n,b:f,floor2:T}));break}"""%str(other).lower())
box=lambda pg:pg.evaluate("()=>{const m=document.querySelector('#mapw');return[m.scrollLeft,m.scrollTop]}")
async def hexat(pg,x,y): return await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv').getBoundingClientRect(),q=Math.sqrt(3),s=c.width/(1.8+q*26.5);return[c.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,c.top+.9*s+s+1.5*s*y]}",[x,y])
async def pan(pg,x,y=0): await pg.evaluate("([x,y])=>document.querySelector('#mapw').scrollTo(x,y)",[x,y]); await settle(pg)
async def camera(pg,wide_):
    F=await ends(); at=lambda S,i=0:(S['heroes'][i]['x'],S['heroes'][i]['y'])
    for p in(pg,wide_):
        w=p.viewport_size['width']; await load(p,json.dumps(F['S'])); assert await seen(p,*F['a']),f'the hero is out of sight after a reload at width {w}'; assert await wide(p)<=0
        for k,c in((2,F['b']),(1,F['a'])):# the map shows who is picked in the list, and the page stays where it is, or ends sooner when the panel got shorter
            await p.evaluate("k=>document.querySelector(`.prow:nth-child(${k})`).scrollIntoView({block:'center'})",k); y=await p.evaluate('scrollY'); await p.tap(f'.prow:nth-child({k})'); await settle(p); assert y>0 and await p.evaluate('y=>scrollY-Math.min(y,document.documentElement.scrollHeight-innerHeight)',y)==0,f'picking a hero must not scroll the page at width {w}'
            await p.evaluate("scrollTo(0,0)"); assert await seen(p,*c),f'picked in the list, but out of sight at width {w}'
        await pan(p,0); here=await box(p); await p.evaluate("()=>document.querySelector('[data-fk=offarmor]').click()"); await settle(p); assert (await state(p))['heroes'][0]['eq']['armor'] is None and await box(p)==here,'gear must not move the map'
        await click_cell(p,*F['s']); assert at(await state(p))==tuple(F['s']) and await seen(p,*F['s']),f'out of sight after a step at width {w}'
        await pan(p,9999); await p.tap('#actions .btn'); await settle(p); S=await state(p); assert S['floor']==2 and await seen(p,*at(S)),f'out of sight on the new floor at width {w}'; y,s=await p.evaluate("y=>{const c=document.querySelector('#cv').getBoundingClientRect(),s=c.width/(1.8+Math.sqrt(3)*26.5);return[c.top+1.9*s+1.5*s*y,s]}",at(S)[1]); assert y+s<(await p.locator('#lvl').bounding_box())['y'],f'the level-up panel covers the hero at width {w}'; await p.screenshot(path=f'/tmp/hexdelve-c1_floor2_{w}.png')
        await p.tap('[data-fk=later]'); await settle(p); await p.screenshot(path=f'/tmp/hexdelve-c2_floor2_{w}.png')
    # The second half of a double tap does not walk on, though the map has moved under the finger. The step goes to a hex at the right edge of the box, and the one seven further right, which the map then puts there, could be walked to as well
    D=await node("""const S=%s,h=S.heroes[0];let c=null;for(let k=1;!c;k++){S.seed=S.lseed=S.useed=k;L.populate(S);S.foes=[];S.traps=[];S.mode='explore';S.seen='1'.repeat(W*H);const P=L.paths(S,h),ok=i=>P.d[i]>0&&L.canEnd(S,i%%W,i/W|0,h);c=[...Array(W*H).keys()].find(i=>i%%W>13&&i%%W<19&&i/W>4&&i/W<11&&ok(i)&&ok(i+7))}console.log(JSON.stringify({S,c:[c%%W,c/W|0]}))"""%json.dumps(F['S']))
    await load(pg,json.dumps(D['S'])); xy=await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),m=document.querySelector('#mapw'),q=Math.sqrt(3),s=c.getBoundingClientRect().width/(1.8+q*26.5),X=.9*s+s*q*(x+.5*(y&1))+s*q/2;m.scrollTo(X-m.clientWidth+5,0);const r=c.getBoundingClientRect();return[r.left+X,r.top+.9*s+s+1.5*s*y]}",D['c']); await settle(pg); was=await box(pg)
    for _ in'12': await pg.evaluate("([x,y])=>document.querySelector('#cv').dispatchEvent(new MouseEvent('click',{clientX:x,clientY:y,bubbles:true}))",xy)
    await settle(pg); assert await box(pg)!=was and at(await state(pg))==tuple(D['c']),'a double tap must not walk twice'
    # The same by finger, on a hex at the top edge of the screen while the page is scrolled down a little
    p=wide_; n=0; E=await node("const S=%s;S.seed=S.lseed=S.useed=2;L.populate(S);S.foes=[];S.traps=[];S.loot=[];S.mode='explore';S.seen='1'.repeat(W*H);console.log(JSON.stringify(S))"%json.dumps(F['S']))
    for s,top in((220,60),(260,60)):
        await load(p,json.dumps(E)); await p.evaluate("([s,t])=>{scrollTo(0,s);document.querySelector('#mapw').scrollTop=t}",[s,top]); await p.wait_for_timeout(420)# or the jump on opening still holds taps back
        cs=await p.evaluate("()=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5),o=[];for(let y=0;y<18;y++)for(let x=0;x<26;x++){const X=r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,Y=r.top+.9*s+s+1.5*s*y;if(Y>4&&Y<28&&document.elementFromPoint(X,Y)===c)o.push([x,y,X-4,Y])}return o}")
        c=await node("const S=%s,h=S.heroes[0],P=L.paths(S,h),d=%d,ok=(x,y)=>y>=0&&P.d[I(x,y)]>0&&L.canEnd(S,x,y,h);console.log(JSON.stringify(%s.find(([x,y])=>ok(x,y)&&ok(x-(d&1&~y),y-d))||null))"%(json.dumps(E),round((s-105)/22.5),json.dumps(cs)))# 105: where the map box would be wholly on screen. The hex that would then lie there can be walked to as well
        if not c: continue
        n+=1; y=await p.evaluate('scrollY'); await p.touchscreen.tap(*c[2:]); await settle(p); assert at(await state(p))==tuple(c[:2]); await p.touchscreen.tap(*c[2:]); await settle(p); assert at(await state(p))==tuple(c[:2]),'a double tap at the top edge must not walk twice'; assert await p.evaluate('scrollY')==y,'a step must not scroll the page'
    assert n,'no hex at the top edge could be tried'
# A double click or tap does what one does, also when something else has come to lie under its second half. Keys and later clicks are not held back
async def doubles(pg,phone):
    # a button between two taps on one hex makes the second a new one
    S=await fight(); await load(pg,json.dumps(S)); F=S['foes'][0]; at=await hexat(pg,F['x'],F['y']); await stop(pg); await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),go=e=>e.dispatchEvent(new MouseEvent('click',{detail:1,clientX:e===c?x:5,clientY:e===c?y:5,bubbles:true,cancelable:true})),sk=()=>document.querySelector('[data-fk=skstrike]');go(sk());go(c);go(sk());go(c)}",at); assert (await state(pg))['foes'][0]['hp']==F['hp']-14,'both strikes count'
    async def twice(p,q=None,at=None):
        if q: b=p.locator(q); await b.scroll_into_view_if_needed(); b=await b.bounding_box(); at=[b['x']+b['width']/2,b['y']+b['height']/2]
        await stop(p)
        if p is pg: await p.mouse.click(*at,click_count=2)
        else: await p.touchscreen.tap(*at); await soon(p); await p.touchscreen.tap(*at)
        await settle(p); return at
    for p in(pg,phone):
        # gear: worn and taken off once
        S=(await save(geared=True))['S']; worn=lambda T:[(T['heroes'][0]['eq'][s] or {}).get('id') for s in('weapon','armor','trinket')]
        for q,want in(('eqb1',['w0','b1','w2']),('eqb2',['b2','w1','w2']),('offweapon',[None,'w1','w2']),('offarmor',['w0',None,'w2'])):
            await load(p,json.dumps(S)); await twice(p,f'[data-fk={q}]'); assert worn(await state(p))==want,f'{q} twice: {worn(await state(p))}'
        await p.focus('[data-fk=eqb1]'); await p.keyboard.press('Enter'); assert worn(await state(p))==['w0','b1','w2'],'a key need not wait'
        # a skill: picked and kept, put away by a click of its own
        await load(p,json.dumps(await fight())); on=lambda:p.locator('[data-fk=skstrike]').get_attribute('aria-pressed'); at=await twice(p,'[data-fk=skstrike]'); assert await on()=='true','a double click must leave the skill picked'
        await later(p); await p.mouse.click(*at); assert await on()=='false','a later click puts it away'
    # on the map: a blow that kills does not walk the hero into the empty hex, and a look at a foe is one look. The hex beside it is another matter, however quick
    B=await fight(); B['heroes'][1]['ap']=0; B['foes'].append({**B['foes'][0],'id':'g'}); B['foes'][0]['hp']=3; D=await node("const S=%s,m=L.mapOf(S),h=S.heroes[0],f=S.foes[1],i=[...L.vis(S)].find(i=>m.t[i]&&!L.occupied(S,i%%W,i/W|0)&&L.hd(i%%W,i/W|0,h.x,h.y)>2);f.x=i%%W;f.y=i/W|0;const P=L.paths(S,h),ok=([x,y])=>P.d[I(x,y)]>0&&L.canEnd(S,x,y,h),a=L.cellsWithin(h.x,h.y,1).find(ok),Q=L.paths({...S,heroes:[{...h,x:a[0],y:a[1]},...S.heroes.slice(1)]},{...h,x:a[0],y:a[1],mp:h.mp-P.d[I(...a)]});console.log(JSON.stringify({S,a,b:L.cellsWithin(...a,1).find(([x,y])=>(x!==a[0]||y!==a[1])&&Q.d[I(x,y)]>0&&L.canEnd(S,x,y,h)&&!(x===h.x&&y===h.y))}))"%json.dumps(B))
    for p in(pg,phone):
        hex_=lambda c:p.evaluate("([x,y])=>{const r=document.querySelector('#cv').getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y]}",c); S=D['S']; me=S['heroes'][0]; f=[S['foes'][0]['x'],S['foes'][0]['y']]; at=lambda T:[T['heroes'][0]['x'],T['heroes'][0]['y']]
        async def ready(): await load(p,json.dumps(S)); await p.evaluate("scrollTo(0,0)"); await later(p)
        await ready(); await p.evaluate("()=>document.querySelector('[data-fk=skstrike]').click()"); await twice(p,at=await hex_(f)); T=await state(p); assert len(T['foes'])==1 and at(T)==at(S),f'a double tap on the last blow walks the hero off: {at(T)}'
        await later(p); await p.evaluate("()=>document.querySelector('#cv').scrollIntoView({block:'nearest'})"); await later(p); xy=await hex_(f); await (p.mouse.click(*xy) if p is pg else p.touchscreen.tap(*xy)); assert at(await state(p))==f,'a later tap walks there'
        await ready(); g=S['foes'][0]; xy=await hex_(f); await twice(p,at=xy); await p.evaluate("()=>document.querySelector('#cv').dispatchEvent(new MouseEvent('mouseleave'))"); assert await p.locator('#foe.pin:not([hidden])').count()==1,'a double tap on a foe shows its card'; await later(p); await (p.mouse.click(*xy) if p is pg else p.touchscreen.tap(*xy)); assert await p.locator('#foe.pin:not([hidden])').count()==0,'a later tap closes it'
        await ready()
        for c in(D['a'],D['b']): xy=await hex_(c); await (p.mouse.click(*xy) if p is pg else p.touchscreen.tap(*xy)); await p.evaluate("()=>{const t=performance.now()+150;performance.now=()=>t}")
        assert at(await state(p))==D['b'],'two quick taps on neighbouring hexes are two steps'
    # a press that brings up the end screen does not press its button, nor does one on that button take out a hero. tap2: the second half of a tap on q, on what lies there now
    async def tap2(q,to): await phone.locator(q).scroll_into_view_if_needed(); b=await phone.locator(q).bounding_box(); x,y=b['x']+b['width']/2,b['y']+b['height']/2; await stop(phone); await phone.touchscreen.tap(x,y); await settle(phone); await soon(phone); await half(to,x,y)
    half=lambda to,x,y:phone.evaluate("([q,x,y])=>document.querySelector(q).dispatchEvent(new PointerEvent('click',{detail:1,pointerType:'touch',clientX:x,clientY:y,bubbles:true,cancelable:true}))",[to,x,y])
    S=await fight(); [h.update(hp=min(h['hp'],1),ap=0) for h in S['heroes']]; S['heroes']=S['heroes'][:1]; await load(phone,json.dumps(S)); await tap2('[data-fk=end]','#ovb'); assert (await state(phone))['phase']=='lost' and await phone.locator('#over').is_visible(),'a double tap on End turn must not skip the end screen'
    await load(phone,json.dumps({**await fight(),'phase':'won'})); await tap2('#ovb','.hc .x'); T=await state(phone); assert T['phase']=='lobby' and len(T['heroes'])==3,'a double tap on the way to the party room must not take out a hero'
    for n in(2,1,0): await later(phone); await half('.hc .x',99,99); assert len((await state(phone))['heroes'])==n,'one after the other'
    # the map behind a panel or a screen that closes. First the hexes that lie under a button, then a dungeon where the hero could walk to one of them
    await pg.set_viewport_size({'width':1280,'height':720}); under=lambda b:pg.evaluate("b=>{const r=document.querySelector('#cv').getBoundingClientRect(),k=Math.sqrt(3),s=r.width/(1.8+k*26.5),o=[];for(let y=0;y<18;y++)for(let x=0;x<26;x++){const X=r.left+.9*s+s*k*(x+.5*(y&1))+s*k/2,Y=r.top+.9*s+s+1.5*s*y;if(X>b.x+4&&X<b.x+b.width-4&&Y>b.y+4&&Y<b.y+b.height-4)o.push([x,y,X,Y])}return o}",b); place=lambda S:(S['heroes'][0]['x'],S['heroes'][0]['y'])
    S=(await save())['S']; S['heroes'][0].update(lvl=2,pick=['tough','power','bash'])
    q='#lvl [data-fk=uppower]'
    await load(pg,json.dumps(S)); await pg.click('.side [data-fk=lvl]'); cs=await under(await pg.locator(q).bounding_box()); assert cs,'no hex under '+q
    D=await node("const S=%s,h=S.heroes[0];let c;for(let k=1;!c&&k<3000;k++){S.seed=S.lseed=S.useed=k;L.populate(S);S.foes=[];S.traps=[];S.loot=[];S.mode='explore';S.seen='1'.repeat(W*H);const P=L.paths(S,h);c=%s.find(([x,y])=>P.d[I(x,y)]>0&&L.canEnd(S,x,y,h))}console.log(JSON.stringify({S,c}))"%(json.dumps(S),json.dumps(cs)))
    await load(pg,json.dumps(D['S'])); await pg.click('.side [data-fk=lvl]'); await later(pg); await twice(pg,at=D['c'][2:]); assert await pg.locator('#lvl').is_hidden() and place(await state(pg))==place(D['S']),q+' twice must not walk the hero off'
    await later(pg); await pg.mouse.click(*D['c'][2:]); assert place(await state(pg))==tuple(D['c'][:2]),'a later click walks there'
    # the same when the dungeon takes the place of the party room, which is one column here, so that its button lies where a run begins
    await pg.set_viewport_size({'width':850,'height':860})
    async def room(): await pg.evaluate("()=>localStorage.clear()"); await pg.goto('about:blank'); await pg.goto(PAGE); await pg.click('#solo'); await pg.click('#addb'); await pg.evaluate("()=>{document.body.style.paddingBottom='600px';document.querySelector('#startb').scrollIntoView({block:'center'})}"); return await pg.locator('#startb').bounding_box()
    b=await room(); await pg.click('#startb'); await settle(pg); cs=await under(b); assert cs,f'no hex under the start button: {b}'
    D=await node("const R=L.newState('solo','solo');let o;R.solo=true;L.apply(R,'solo',{t:'add',cls:'knight',name:''});for(let k=0;!o&&k<3000;k++){L.Math.random=()=>(k+.5)/1e9;const S=JSON.parse(JSON.stringify(R));L.apply(S,'solo',{t:'start'});const h=S.heroes[0],P=L.paths(S,h),c=S.mode==='explore'&&%s.find(([x,y])=>P.d[I(x,y)]>0&&L.canEnd(S,x,y,h));if(c)o={k,c,at:[h.x,h.y]}}console.log(JSON.stringify(o))"%json.dumps(cs))
    await room(); await pg.evaluate("v=>{Math.random=()=>v}",(D['k']+.5)/1e9); await later(pg); await twice(pg,at=D['c'][2:])
    S=await state(pg); assert S['seed']==D['k'] and await pg.locator('#game').is_visible() and list(place(S))==D['at'],'a double click on Enter the dungeon must not walk the hero off'
    await later(pg); await pg.mouse.click(*D['c'][2:]); assert list(place(await state(pg)))==D['c'][:2],'a later click walks there'
# A strike on an explosive elite fells the hero, and the end of the fight lifts him. The last word on him is his health, not his fall
async def heard(pg):
    S=await fight(); S['heroes'][0]['hp']=14; S['foes'][0].update(hp=2,el='explosive',dmg=12); await load(pg,json.dumps(S)); await pg.wait_for_timeout(200); await pg.click('[data-fk=skstrike]'); await pg.mouse.click(*await hexat(pg,S['foes'][0]['x'],S['foes'][0]['y'])); T=await state(pg); assert T['mode']=='explore' and not T['heroes'][0]['down']
    t=await pg.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#saylog').textContent.trim()),200))"); n,h=T['heroes'][0]['name'],T['heroes'][0]; assert t.index(n+' falls!')<t.index('bursts')+60 and f'{n} {h["hp"]} of {h["mhp"]} HP.' in t and t.index(n+' falls!')<t.index('silent'),t
# A phone that is turned in a fight still shows the chosen hero. The page stays where it is, and so does the map when only the address bar comes or goes
async def turned(pg):
    S=await node("const S=%s,c=L.mapOf(S).rooms.flatMap(r=>r.cells).sort((a,b)=>b[1]-a[1])[0],h=S.heroes[0];S.foes[0].x=h.x;S.foes[0].y=h.y;[h.x,h.y]=c;console.log(JSON.stringify(S))"%json.dumps(await fight())); h=S['heroes'][0]
    for keys_ in(False,True):
        await pg.set_viewport_size({'width':375,'height':667}); await load(pg,json.dumps(S)); assert await seen(pg,h['x'],h['y'])
        if keys_: await pg.keyboard.press('Tab'); await pg.focus('#cv')
        await pan(pg,0,0); here=await box(pg); await pg.set_viewport_size({'width':375,'height':610}); await settle(pg); assert await box(pg)==here and not await seen(pg,h['x'],h['y']),'the address bar must not move the map'
        await pg.evaluate("scrollTo(0,30)"); await pg.set_viewport_size({'width':667,'height':375}); await settle(pg); assert await seen(pg,h['x'],h['y']),'the hero is out of sight once the phone is turned'; assert await pg.evaluate('scrollY')==30,'the page must stay where it is'; await pg.screenshot(path='/tmp/hexdelve-c5_turned.png')
    # a window made a little narrower leaves the map where the player has put it
    await pg.set_viewport_size({'width':375,'height':667}); await load(pg,json.dumps(S)); await pan(pg,0,0); here=await box(pg); await pg.set_viewport_size({'width':374,'height':667}); await settle(pg); assert await box(pg)==here and not await seen(pg,h['x'],h['y']),'the map must stay where the player has put it'
# A run that starts out of sight, in phone landscape. Every screen opens at its top
async def tops(pg):
    y=lambda:pg.evaluate('scrollY'); down=lambda:pg.evaluate('scrollTo(0,9999)'); k=await node("let k=1;for(;;k++){const r=L.getMap(k,1).rooms[0];if(r.y>=11)break}console.log(k)")
    await down(); assert await y()>0; await pg.tap('#solo'); await settle(pg); assert await y()==0,'the party room opens at its top'; await pg.tap('#addb'); await pg.tap('#addb'); assert await y()>0,'adding a hero must not scroll'
    await pg.evaluate("v=>{window.dice=Math.random;Math.random=()=>v}",(k+.5)/1e9); await pg.tap('#startb'); await settle(pg); await pg.evaluate("()=>{Math.random=dice}"); S=await state(pg); assert S['seed']==k and await y()==0,'the run opens at its top'
    await pg.screenshot(path='/tmp/hexdelve-c3_start_landscape.png'); assert await seen(pg,S['heroes'][0]['x'],S['heroes'][0]['y']),'the hero is out of sight at the start'
    S['phase']='won'; await load(pg,json.dumps(S)); await down(); await pg.tap('#ovb'); await settle(pg); assert await pg.locator('#lobby').is_visible() and await y()==0; await down(); await pg.tap('#leave'); await settle(pg); assert await pg.locator('#home').is_visible() and await y()==0
    await down(); await pg.go_back(); await settle(pg); assert await pg.locator('#lobby').is_visible() and await y()==0,'back opens the party room at its top'
    # the end screen in a window too short for it: everything can be scrolled to
    await pg.set_viewport_size({'width':320,'height':256}); await load(pg,json.dumps({**S,'phase':'lost'})); await pg.screenshot(path='/tmp/hexdelve-c4_end_short.png')
    for q,to in(('#ovt',0),('#ovb',9999)): b=await pg.evaluate("([q,to])=>{document.querySelector('#over').scrollTo(0,to);const r=document.querySelector(q).getBoundingClientRect();return[r.top,r.bottom]}",[q,to]); assert b[0]>=0 and b[1]<=256,f'{q} is cut off: {b}'
# With others in the party: their steps and other news leave the map where it is, also while my own step is on its way
async def company(pg):
    F=await ends(True); S=F['S']; me,you=S['heroes']; put=lambda:pg.evaluate("s=>window.__set('g/abcde',s)",S); n=await node("const S=%s,m=L.mapOf(S);console.log(JSON.stringify(m.rooms[m.rooms.length-1].cells[0]))"%json.dumps(S))
    async def push(**o): S['rev']+=1; S.update(o); await put(); await settle(pg)
    await pg.evaluate("async()=>{const d=await claude.use('db'),f=d.doc;d.doc=k=>{const r=f(k),a=r.acquire;r.acquire=async o=>{await new Promise(z=>setTimeout(z,window.slow||0));return a(o)};return r}}"); await put(); await pg.evaluate("location.hash='party-abcde'"); await pg.wait_for_selector('.prow'); await settle(pg); assert await seen(pg,*F['a'])
    # my hero is chosen, then theirs: what they do moves nothing
    here=await box(pg); you['x'],you['y']=F['s']; await push(); assert await box(pg)==here; await pg.tap('.prow:nth-child(2)'); await pg.evaluate("scrollTo(0,0)"); await settle(pg); assert await seen(pg,*F['s']); here=await box(pg); you['x'],you['y']=F['b']; await push(); assert await box(pg)==here,'somebody else’s step must not move the map'
    await pg.keyboard.press('Tab'); await pg.focus('#cv'); await pg.keyboard.press('Home'); here=await box(pg); you['x'],you['y']=F['s']; await push(); assert await box(pg)==here; await pg.keyboard.press('ArrowRight'); await settle(pg); assert await box(pg)==here,'nor take the keyboard cursor along'
    # my hero is carried along by what they do while I read the log: the map shows it, the page stays
    await pg.tap('.prow:nth-child(1)'); await pg.evaluate("document.querySelector('#logt').scrollIntoView()"); y=await pg.evaluate('scrollY'); me['x'],me['y']=F['b']; you['x'],you['y']=F['s']; await push(); assert y>0 and await pg.evaluate('scrollY')==y,'a carried hero must not pull the page away'; await pg.evaluate("scrollTo(0,0)"); assert await seen(pg,*F['b']); me['x'],me['y']=F['a']; await push()
    # a step that takes its time: the map goes along, but not when I have looked elsewhere meanwhile
    await pg.tap('.prow:nth-child(1)'); you['x'],you['y']=F['b']; await push(); saved=lambda to:until(lambda:pg.evaluate("x=>{const h=window.__get('g/abcde').heroes[0];return h.x===x[0]&&h.y===x[1]}",to),'my step is saved')
    await pan(pg,0); await click_cell(pg,*F['s']); await saved(F['s']); await settle(pg); assert await seen(pg,*F['s']); await pg.evaluate("window.slow=300"); await click_cell(pg,*F['a']); await pan(pg,40); here=await box(pg); await saved(F['a']); await pg.wait_for_timeout(350); assert await box(pg)==here,'a step that arrives late must not pull the map away'
    S.update(json.loads(json.dumps(await pg.evaluate("window.__get('g/abcde')")))); await push(log=[{'t':'News','k':''}]); assert await pg.text_content('#log')=='News' and await box(pg)==here
    # they lead the way down while my finger is on the map
    await pg.evaluate("scrollTo(0,0)"); c=await pg.context.new_cdp_session(pg); touch=lambda t,*p:c.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':x,'y':300} for x in p]})
    await pan(pg,300); await touch('touchStart',100); [await touch('touchMove',x) for x in(120,140,160)]; await settle(pg); here=await box(pg); assert here[0]<300,'the finger must scroll the map'
    T=F['floor2']; await push(floor=2,tf=T['tf'],loot=T['loot'],traps=T['traps'],vault=T['vault'],haven=T['haven'],seen=T['seen'],foes=[],heroes=[{**h,'x':t['x'],'y':t['y']} for h,t in zip(S['heroes'],T['heroes'])]); assert await pg.text_content('#gfloor')=='Floor 2 of 3'; await pg.wait_for_timeout(350); assert await box(pg)==here,'the map must wait for the finger'
    await touch('touchEnd'); h=S['heroes'][0]; await until(lambda:seen(pg,h['x'],h['y']),'the map shows the new floor once the finger is gone')
    # a new map may scroll the page, but not away from what has the keyboard
    row=lambda:pg.evaluate("()=>{const e=document.querySelector('.prow');e.scrollIntoView();return e.getBoundingClientRect().top}"); back=lambda f,A:push(floor=f,tf=A['tf'],loot=A['loot'],traps=A['traps'],vault=A['vault'],haven=A['haven'],seen=A['seen'],heroes=[{**h,'x':t['x'],'y':t['y']} for h,t in zip(S['heroes'],A['heroes'])])
    F=await ends(True); await pg.keyboard.press('Tab'); await pg.focus('.prow'); t=await row(); await back(1,F['S']); assert await pg.evaluate("()=>document.activeElement.getBoundingClientRect().top")==t,'the focused row must stay on screen'
    await pg.evaluate("()=>document.activeElement.blur()"); await row(); await back(2,T); h=S['heroes'][0]; assert await seen(pg,h['x'],h['y']),'a new floor brings the map on screen'
# Scrollbars that take up room, at window sizes where the map and its scrollbar used to chase each other. guard: a browser that can't keep the room free
async def bars(open_):
    S=json.dumps(await fight())
    for guard in(False,True):
        pg=await open_(classic=True,viewport={'width':1366,'height':764}); await load(pg,S)
        if guard: await pg.add_style_tag(content='.mapw{scrollbar-gutter:auto!important}')
        for w,h in((1366,764),(1280,710),(1920,1105),(1920,1123)):
            await pg.set_viewport_size({'width':w,'height':h}); await settle(pg)
            d=await pg.evaluate("""async()=>{const c=document.querySelector('#cv'),m=document.querySelector('#mapw'),o=[];for(let i=0;i<14;i++){await new Promise(r=>requestAnimationFrame(r));o.push(c.style.width)}const b=document.createElement('div');b.style.cssText='width:50px;height:50px;overflow:scroll';document.body.append(b);const bar=50-b.clientWidth;b.remove();return{sizes:[...new Set(o.slice(4))],bar,gap:m.clientWidth-c.offsetWidth,strip:m.offsetWidth-m.clientWidth}}""")
            assert d['bar']>0,'this browser hides its scrollbars'; assert len(d['sizes'])==1,f'the map never comes to rest at {w}x{h}: {d}'; assert 0<=d['gap']<=(d['bar'] if guard else 1) and d['strip']<=d['bar'],f'room left beside the map at {w}x{h}: {d}'
        await pg.context.close()
# Solo runs and the browser's storage: #solo goes on with the saved run, or opens a new party. Without storage the run lives as long as the page, and the page says so, once
async def saved(pg,blocked):
    toast=pg.locator('#toast'); S=await fight(); await load(pg,json.dumps(S)); await pg.reload(); await settle(pg); assert await pg.locator('#game').is_visible() and await pg.text_content('#gmode')=='Combat · round 1','a reload must go on with the run'; assert await state(pg)==S and await toast.is_hidden()
    await pg.evaluate("()=>{localStorage.clear();window.n=0}"); await pg.reload(); await pg.evaluate("()=>{window.n=0;addEventListener('hashchange',()=>n++)}"); await pg.wait_for_timeout(150); assert await pg.locator('#lobby').is_visible() and await pg.text_content('#lcount')=='0 of 6' and await pg.evaluate('n')==0,'without a saved run a new party opens'; await pg.click('#addb'); await settle(pg); assert await toast.is_hidden() and len((await state(pg))['heroes'])==1
    async def home_and_back(p): await p.click('.brand'); await settle(p); assert await p.locator('#home').is_visible(); await p.click('#solo'); await settle(p)
    # full: what was saved before stays in storage, but the run in memory is the newer one
    await load(pg,json.dumps(S)); await pg.evaluate("()=>{window.put=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('full','QuotaExceededError')}}"); await pg.click('[data-fk=skhold]'); await settle(pg); t=await pg.text_content('#toast'); assert await toast.is_visible() and 'can’t save' in t and 'reload' in t,t; await pg.screenshot(path='/tmp/hexdelve-c4_unsaved.png')
    await home_and_back(pg); assert 'AP 1/2' in await pg.text_content('#selcard') and (await state(pg))['heroes'][0]['ap']==2,'the run in memory goes on'
    await pg.evaluate("()=>{document.querySelector('#toast').hidden=true}"); await pg.click('[data-fk=skstrike]'); f=S['foes'][0]; await click_cell(pg,f['x'],f['y']); assert 'AP 0/2' in await pg.text_content('#selcard') and await toast.is_hidden(),'said once is enough'
    # storage has room again. Another tab's run is not this one, but this run taken further by another tab is the one to go on with
    far=lambda **o:pg.evaluate("s=>{Storage.prototype.setItem=put;localStorage.setItem('hexdelve-solo',s)}",json.dumps({**S,'rev':S['rev']+9,**o})); await far(created=S['created']+1); await home_and_back(pg); assert 'AP 0/2' in await pg.text_content('#selcard'); await far(round=7); await home_and_back(pg); assert await pg.text_content('#gmode')=='Combat · round 7','the run another tab has taken further must not be lost'
    # blocked: it can't even be looked at
    p=blocked; await p.click('#solo'); await p.click('#addb'); assert 'can’t save' in await p.text_content('#toast') and await p.locator('#toast').is_visible(); await home_and_back(p); assert await p.text_content('#lcount')=='1 of 6'; await p.click('#startb'); await settle(p); await home_and_back(p); assert await p.locator('#game').is_visible() and await p.text_content('#gfloor')=='Floor 1 of 3'
    await p.evaluate("location.hash='party-abcde'"); await settle(p); await p.evaluate("location.hash=''"); await settle(p); await p.click('#solo'); assert await p.locator('#game').is_visible(),'a look at a party must not cost the run'; await p.reload(); await settle(p); assert await p.locator('#lobby').is_visible()
# One solo run in two tabs: the tab that is behind shows what the other has saved and never saves over it. A page is not told of its own writes to storage, so writing from the old tab itself shows what it does when it has not been told
async def tabs(pg):
    q=await pg.context.new_page(); bad=[]; q.on('pageerror',lambda e:bad.append(str(e))); await q.route('**/fonts.googleapis.com/**',lambda r:r.abort()); toast=pg.locator('#toast')
    async def told(text,what): await until(toast.is_visible,what); t=await toast.text_content(); assert text in t,t; await pg.evaluate("()=>{document.querySelector('#toast').hidden=true}")
    put=lambda o:pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",json.dumps(o)); ap=lambda n:_has(pg,'#selcard',f'AP {n}/2')
    async def _has(p,k,x): return x in await p.text_content(k)
    HERE='went on in another tab'; OTHER='Another run was started in another tab'; NEWER='A newer version of the game has saved a run'; S=await fight(); await load(pg,json.dumps(S)); await q.goto(PAGE+'#solo'); await settle(q); await q.click('[data-fk=skhold]'); await until(lambda:ap(1),'the other tab must follow'); await told(HERE,'the player is told'); d=await state(pg); assert d['rev']==S['rev']+1
    # not told: the click is not used, the newer run comes up and stays in storage
    n={**d,'rev':d['rev']+5,'round':7}; await put(n); await pg.click('[data-fk=skstrike]'); f=S['foes'][0]; await click_cell(pg,f['x'],f['y']); await told(HERE,'the old tab must look before it saves'); assert await pg.text_content('#gmode')=='Combat · round 7' and await state(pg)==n
    # home, and back with the browser's button
    d=await state(pg); await pg.click('.brand'); await settle(pg); n={**d,'rev':d['rev']+5,'round':9}; await put(n); await pg.go_back(); await settle(pg); await told(HERE,'back to the run'); assert await pg.text_content('#gmode')=='Combat · round 9' and await state(pg)==n
    # out of sight it waits, and says so when the player comes back
    await pg.evaluate("()=>{window.hid=true;Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.hid})}"); await q.reload(); await settle(q); await q.click('[data-fk=skstrike]'); f=n['foes'][0]; await click_cell(q,f['x'],f['y']); assert (await state(q))['rev']==n['rev']+1; await pg.wait_for_timeout(150); assert await toast.is_hidden(); await pg.evaluate("()=>{window.hid=false;document.dispatchEvent(new Event('visibilitychange'))}"); await told(HERE,'told on coming back')
    # saved by a page newer than this one can read: one action is refused, a double tap counts as one, and then the player may go on. A run that is only broken, or whose count is no number, stands in nobody's way
    pin=pg.locator('[data-fk=skhold]'); d=await state(pg); hold=lambda o:put({**o,'heroes':[{**h,'ap':2,'cd':{}} for h in o['heroes']]})
    async def ready(): await hold({**S,'rev':20}); await pg.reload(); await settle(pg); assert await pin.is_enabled()
    await ready(); n={**S,'rev':30,'v':99,'phase':'camp'}; await put(n); await pin.dblclick(); await told(NEWER,'a run this page cannot read'); assert await state(pg)==n,'a double tap'; await pg.wait_for_timeout(450); await pin.click(); assert (await state(pg))['rev']==21,'it must never block for good'
    for what,o in(('broken',{'rev':30,'phase':'camp'}),('newer, odd rev',{'rev':'30','v':99,'phase':'camp'}),('odd rev',{'rev':'30'})):
        await ready(); await pg.evaluate("()=>{document.querySelector('#toast').hidden=true}"); await put({**S,**o}); await pin.click(); assert (await state(pg))['rev']==21 and await toast.is_hidden(),what
    # the chest the other tab has opened does not open here a second time
    f=await save(); await load(pg,json.dumps(f['S'])); await q.goto('about:blank'); await q.goto(PAGE+'#solo'); await settle(q); await click_cell(q,f['c']['x'],f['c']['y']); assert await q.locator('#find').is_visible(); await told(HERE,'the chest'); assert await pg.locator('#find').is_hidden() and len((await state(pg))['bag'])+sum(1 for h in (await state(pg))['heroes'] for i in h['eq'].values() if i)==1
    # a new party on purpose takes the place of the old run, however far that was
    await pg.evaluate("()=>{location.hash=''}"); await settle(pg); await pg.click('#newp'); await pg.click('#addb'); await settle(pg); d=await state(pg); assert d['phase']=='lobby' and len(d['heroes'])==1 and await toast.is_hidden(),'a new run on purpose'
    # a run left open in an old tab must not replace the one started since, however far it was. Told or not told. Who has not saved yet, or cannot, is not behind
    await ready(); n={**S,'rev':2,'created':S['created']-5,'round':4}; await put(n); await pin.click(); await told(OTHER,'a new run in another tab'); assert await state(pg)==n and await pg.text_content('#gmode')=='Combat · round 4'; await ready(); await q.goto('about:blank'); await q.goto(PAGE); await settle(q); await q.click('#newp'); await q.click('#addb'); await told(OTHER,'the new run comes up'); assert await pg.locator('#lobby').is_visible() and await pg.text_content('#lcount')=='1 of 6'; await pg.click('#addb'); assert (await state(pg))['rev']==2 and len((await state(pg))['heroes'])==2
    await ready(); await pg.evaluate("()=>{window.put=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw new DOMException('full','QuotaExceededError')}}"); await pin.click(); await told('can’t save','not saved'); await pg.evaluate("()=>{Storage.prototype.setItem=put}"); await put({**n,'rev':40}); await pg.click('[data-fk=end]'); await pg.wait_for_timeout(450); await pg.click('[data-fk=endyes]'); d=await state(pg); assert d['created']==S['created'] and d['rev']==22 and await toast.is_hidden(),'a run that is nowhere else must not be given up'
    # two empty party rooms, opened because nothing was saved: the one left behind must not wipe out the run that began in the other
    async def empty(raw=None): await pg.evaluate("s=>{localStorage.clear();if(s)localStorage.setItem('hexdelve-solo',s)}",raw and json.dumps(raw)); await pg.reload(); await settle(pg); assert await pg.text_content('#lcount')=='0 of 6' and await toast.is_hidden()
    await empty(); n={**S,'rev':3}; await put(n); await pg.click('#addb'); await told(OTHER,'an empty room is behind any run'); assert await state(pg)==n and await pg.locator('#game').is_visible()
    # the same after a reload, with a run that only a newer page can read, and with one that is merely broken
    n={**S,'rev':30,'v':99,'phase':'camp'}; await empty(n); await pg.click('#addb'); await told(NEWER,'the newer run'); assert await state(pg)==n; await pg.wait_for_timeout(450); await pg.click('#addb'); assert (await state(pg))['rev']==1 and await toast.is_hidden()
    await empty({**S,'rev':30,'phase':'camp'}); await pg.click('#addb'); assert (await state(pg))['rev']==1 and await toast.is_hidden(),'a broken save is in nobody’s way'
    n={**S,'rev':1}; await put(n); await pg.click('#addb'); await told(OTHER,'a run this tab began is replaced as well'); assert await state(pg)==n; assert not bad,bad
# The way out of a solo run: a quiet button at the end of the panel and a question, then the party room with the same heroes at level 1
async def giveup(pg,touch):
    tag='mobile' if touch else 'desktop'; press=(lambda q:pg.tap(q)) if touch else (lambda q:pg.click(q)); ask=lambda:pg.locator('#quitq').count(); fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id"); Q='[data-fk=quit]'; toast=pg.locator('#toast')
    async def back(S,what):# what is left of run S
        T=await state(pg); assert T['phase']=='lobby' and T['created']==S['created'] and T['rev']==S['rev']+1,f'{what}: {T["phase"]} {T["rev"]}'; assert [(h['id'],h['name'],h['lvl'],h['hp']==h['mhp'],h['down'],h['up'],h['pick']) for h in T['heroes']]==[(h['id'],h['name'],1,True,False,[],[]) for h in S['heroes']] and T['bag']==[] and T['found'] is None,what
        assert await pg.locator('#lobby').is_visible() and await pg.evaluate('scrollY')==0 and await wide(pg)<=0 and await pg.locator('#lheroes .hc b').all_text_contents()==[h['name'] for h in S['heroes']]; await press('#startb'); await settle(pg); assert (await state(pg))['phase']=='play' and await pg.locator('#game').is_visible() and await pg.locator('#find').is_hidden() and await pg.locator('#lvl').is_hidden() and await pg.locator('[aria-pressed=true][data-fk^=sk]').count()==0,'and on to the next run'
    async def twice():# a double tap asks, and only a later tap answers
        await stop(pg); await press(Q); assert await ask()==1; await soon(pg); await pg.evaluate("()=>document.querySelector('[data-fk=quityes]').click()"); assert await ask()==1 and (await state(pg))['phase']=='play','a double tap must not give up'; await tick(pg); await pg.wait_for_timeout(450); await press('[data-fk=quityes]'); await settle(pg)
    # in a fight, with a skill chosen
    S=await fight(); S['heroes'][0]['lvl']=3; await load(pg,json.dumps(S)); assert await pg.evaluate("()=>{const q=document.querySelector('#quit');return q===document.querySelector('.side').lastElementChild&&q.querySelector('button').getBoundingClientRect().height>=44}"); await press('[data-fk=skstrike]'); await press(Q); assert await pg.text_content('#quitq')=='Give up this run? Your heroes go back to the party room at level 1, without their gear.' and await pg.locator('[data-fk=skstrike]').get_attribute('aria-pressed')=='true'
    assert await pg.evaluate("()=>[...document.querySelectorAll('#quit button')].every(b=>{const r=b.getBoundingClientRect();return r.height>=44&&r.top>=0&&r.bottom<=innerHeight})") and await wide(pg)<=0,'question and answers on screen'; await pg.screenshot(path=f'/tmp/hexdelve-g1_ask_{tag}.png')
    await press('[data-fk=quitno]'); assert await ask()==0 and await state(pg)==S
    for other in('.prow:nth-child(1)','[data-fk=skhold]','[data-fk=end]'): await press(Q); assert await ask()==1; await press(other); assert await ask()==0,other+' must cancel the question'
    await load(pg,json.dumps(S)); await press('[data-fk=skstrike]'); await twice(); await back(S,'in a fight')
    # with an opened chest, and with a level-up choice. On a phone the panel lies over the end of the side panel, so this only works if the button comes out from under it
    f=await save(geared=True); await load(pg,json.dumps(f['S'])); await click_cell(pg,f['c']['x'],f['c']['y']); assert await pg.locator('#find').is_visible(); S=await state(pg); await press(Q); await pg.screenshot(path=f'/tmp/hexdelve-g2_chest_{tag}.png'); assert await pg.evaluate("()=>document.querySelector('[data-fk=quityes]').getBoundingClientRect().bottom<=(innerWidth>900?innerHeight:document.querySelector('#find').getBoundingClientRect().top)"),'the answers lie under the chest'; await press('[data-fk=quitno]'); await twice(); await back(S,'with a chest open')
    S=f['S']; S['heroes'][0].update(lvl=2,pick=['tough','power','bash'],up=[]); await load(pg,json.dumps(S)); await press('[data-fk=lvl]'); assert await pg.locator('#lvl').is_visible(); await twice(); await back(S,'with a choice open')
    # by keyboard: the safe answer has the focus, Escape hands it back, and it goes on in the party room
    S=await fight(); await load(pg,json.dumps(S)); await pg.focus('#keys summary'); await pg.keyboard.press('Tab'); assert await fk()=='quit'; await pg.keyboard.press('Enter'); assert await fk()=='quitno'; await pg.keyboard.press('Escape'); assert await ask()==0 and await fk()=='quit' and await state(pg)==S
    await pg.keyboard.press('Space'); await pg.wait_for_timeout(450); await pg.keyboard.press('Shift+Tab'); assert await fk()=='quityes'; await pg.keyboard.press('Enter'); assert await fk()=='hname'; await back(S,'by keyboard')
    # not once the run is over
    S['phase']='lost'; await load(pg,json.dumps(S)); assert await pg.locator('#quit *').count()==0; await press('#ovb'); assert (await state(pg))['phase']=='lobby'
    # two tabs: the other one follows, and one that is behind gives up nothing
    S=await fight(); await load(pg,json.dumps(S)); q=await pg.context.new_page(); await q.route('**/fonts.googleapis.com/**',lambda r:r.abort()); await q.goto(PAGE+'#solo'); await settle(q); await press('[data-fk=skhold]'); await until(lambda:q.evaluate("()=>document.querySelector('#selcard').textContent.includes('AP 1/2')"),'the other tab follows'); await press(Q); await pg.wait_for_timeout(450); await press('[data-fk=quityes]'); await until(lambda:q.locator('#lobby').is_visible(),'the other tab goes back as well'); assert 'went on in another tab' in await q.text_content('#toast')
    await load(pg,json.dumps(S)); n={**S,'rev':S['rev']+5,'round':7}; await press(Q); await pg.wait_for_timeout(450); await pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",json.dumps(n)); await press('[data-fk=quityes]'); assert await state(pg)==n and await pg.text_content('#gmode')=='Combat · round 7' and 'went on in another tab' in await toast.text_content()
# The keyboard after gear changes hands: the next button of the same kind in the same list has the focus, and the bag itself once nothing is left there. A full bag says why nothing can be taken off, and ? waits while a chest or a choice is open
async def bagkeys(pg):
    K=pg.keyboard; fk=lambda:pg.evaluate("()=>document.activeElement.dataset.fk||document.activeElement.id"); F=await save(geared=True); S=F['S']
    nxt=lambda q,f:pg.evaluate("([q,f])=>{const L=[...document.querySelectorAll(q)],i=L.findIndex(b=>b.dataset.fk===f),b=L.slice(i+1).find(b=>!b.disabled);return b?b.dataset.fk:''}",[q,f])
    async def press(f):
        await pg.focus(f'[data-fk={f}]'); await K.press('Enter')
        if f.startswith('dr'): await pg.wait_for_timeout(450); await K.press('Enter')
        await settle(pg); assert await pg.locator(f'[data-fk={f}]').count()==0,f+' is still there'
    await load(pg,json.dumps(S))
    for q,f in(('#bag [data-fk^=eq]','eqb2'),('#selcard [data-fk^=off]','offarmor'),('#bag [data-fk^=dr]','drb3')):
        want=await nxt(q,f); assert want,f; await press(f); assert await fk()==want,f'after {f} the focus is on {await fk()}, not {want}'
    # nothing of that kind left: the bag
    T=json.loads(json.dumps(S)); T['bag']=T['bag'][3:]; T['heroes'][0]['eq'].update(armor=None,trinket=None); await load(pg,json.dumps(T))
    for f in('drb3','offweapon'): await press(f); assert await fk()=='bagt',f'after {f} the focus is on {await fk()}'
    # a full bag
    T=json.loads(json.dumps(S)); T['bag']=[{**T['bag'][3],'id':f'x{k}'} for k in range(12)]; await load(pg,json.dumps(T)); note=pg.locator('#selcard .note',has_text='The bag is full')
    assert await pg.locator('[data-fk=offweapon]').is_disabled() and await note.is_visible(),'a disabled Take off must say why'; T['bag']=T['bag'][1:]; await load(pg,json.dumps(T)); assert await note.count()==0
    # ? inside the chest and inside the choice
    await load(pg,json.dumps(S)); await click_cell(pg,F['c']['x'],F['c']['y']); await pg.focus('#find [data-fk=close]'); await K.press('?'); assert await fk()=='close' and not await pg.evaluate("()=>document.querySelector('#keys').open"),'? must not leave the chest'
    await K.press('Escape'); assert await pg.locator('#find').is_hidden()
    T=json.loads(json.dumps(S)); T['heroes'][0].update(lvl=2,pick=['tough','power','bash'],up=[]); await load(pg,json.dumps(T)); await pg.focus('[data-fk=lvl]'); await K.press('Enter'); await pg.focus('#lvl [data-fk=uptough]'); await K.press('?'); assert await fk()=='uptough' and not await pg.evaluate("()=>document.querySelector('#keys').open"),'? must not leave the choice'
    await K.press('Escape'); assert await pg.locator('#lvl').is_hidden(); await pg.focus('#cv'); await K.press('?'); assert await pg.evaluate("()=>document.querySelector('#keys').open"),'? still opens the list on the map'
    # the last choice taken by keys hands the focus to the map, not to the first button of the side panel (Take off), so the next Enter changes no gear
    await load(pg,json.dumps(T)); await pg.focus('[data-fk=lvl]'); await K.press('Enter'); await K.press('Tab'); assert await fk()=='uptough'; await K.press('Enter'); await settle(pg); U=await state(pg)
    assert U['heroes'][0]['up']==['tough'] and U['heroes'][0]['pick']==[] and await pg.locator('#lvl').is_hidden(); assert await fk()=='cv',f'after the last choice the focus is on {await fk()}'
    await K.press('Enter'); await settle(pg); V=await state(pg); assert V['heroes'][0]['eq']==U['heroes'][0]['eq'] and V['bag']==U['bag'],'a second Enter must not change gear'
    # a click on the last choice comes after no key, as another player's move would: the focus goes to the hero's row and the page doesn't scroll
    await load(pg,json.dumps(T)); await pg.focus('[data-fk=lvl]'); await K.press('Enter'); await pg.wait_for_timeout(450); y=await pg.evaluate('scrollY'); await pg.click('#lvl [data-fk=uptough]'); await settle(pg)
    assert (await state(pg))['heroes'][0]['up']==['tough'] and await pg.locator('#lvl').is_hidden(); assert await fk()=='p'+T['heroes'][0]['id'] and await pg.evaluate('scrollY')==y,f'after a click on the last choice the focus is on {await fk()}'
# On a phone a tap leaves nothing behind on the map: no way to the hex that was tapped and no area, as no finger is over it any more
async def trail(pg):
    S=await node("const S=%s,[k,c]=S.heroes,P=L.paths(S,c),i=P.d.findIndex((d,i)=>d===3&&L.canEnd(S,i%%W,i/W|0,c)&&L.sees(L.mapOf(S),c.x,c.y,i%%W,i/W|0));k.x=i%%W;k.y=i/W|0;k.hp-=5;console.log(JSON.stringify(S))"%json.dumps(await fight())); k=S['heroes'][0]; await load(pg,json.dumps(S))
    await pg.tap('.prow:nth-child(2)'); await anew(pg); await pg.tap('[data-fk=skmend]'); await anew(pg); await pg.wait_for_timeout(450)
    x,y=await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),m=document.querySelector('#mapw'),q=Math.sqrt(3),at=()=>{const r=c.getBoundingClientRect(),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y]};let [X,Y]=at(),b=m.getBoundingClientRect();m.scrollLeft+=X-(b.left+b.width/2);m.scrollTop+=Y-(b.top+b.height/2);[X,Y]=at();if(Y<0||Y>innerHeight-60)scrollBy(0,Y-innerHeight/2);return at()}",[k['x'],k['y']])
    # what a phone sends for a tap, and nothing after it. Headless Chromium may add a mouseleave when the page changes, which a phone does not
    await settle(pg); await pg.evaluate("([X,Y])=>{const c=document.querySelector('#cv'),o={clientX:X,clientY:Y,bubbles:true};c.dispatchEvent(new PointerEvent('pointerdown',{...o,pointerType:'touch'}));c.dispatchEvent(new MouseEvent('mousemove',o));c.dispatchEvent(new MouseEvent('click',{...o,detail:1}))}",[x,y]); await settle(pg); T=await state(pg); assert T['heroes'][0]['hp']==k['hp']+5 and T['heroes'][1]['ap']==1,'Mend by a tap'
    await pg.wait_for_timeout(1500); a=await look(pg); await pg.evaluate("()=>document.querySelector('#cv').dispatchEvent(new MouseEvent('mouseleave'))"); assert a==await look(pg),'a tap left a way drawn to the hex'
    # the mouse still shows the way, and the keyboard cursor too
    await pg.mouse.move(x,y); assert a!=await look(pg),'a mouse over a hex shows the way'
# The goblin of fight() with much to say, so its card is a tall one
async def wordy(): return await node("const S=%s,f=S.foes[0];f.el='armored';f.arm=2;f.st={};L.ail(f,'poison',2,3);L.ail(f,'burn',2,2);f.st.vuln=2;console.log(JSON.stringify(S))"%json.dumps(await fight()))
# A phone held sideways: the map is a little lower than the card of a foe with much to say. The card lies beside the foe as tall as the map, scrolls by finger to the foe's intent, and never covers its hex. Upright it goes above or below
async def sideways(pg):
    S=await wordy(); f=S['foes'][0]; cdp=await pg.context.new_cdp_session(pg); tall=0
    for w,h in((667,375),(740,360),(844,390),(375,667)):
        await pg.set_viewport_size({'width':w,'height':h}); await load(pg,json.dumps(S))
        x,y,s=await pg.evaluate("([x,y])=>{const c=document.querySelector('#cv'),m=document.querySelector('#mapw'),q=Math.sqrt(3),at=()=>{const r=c.getBoundingClientRect(),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y,s]};let [X,Y]=at(),b=m.getBoundingClientRect();m.scrollLeft+=X-(b.left+b.width/2);m.scrollTop+=Y-(b.top+b.height/2);return at()}",[f['x'],f['y']]); await settle(pg); await pg.touchscreen.tap(x,y); await settle(pg)
        c=await pg.evaluate("()=>{const e=document.querySelector('#foe'),r=e.getBoundingClientRect(),h=document.querySelector('.hint').getBoundingClientRect(),m=document.querySelector('#mapw').getBoundingClientRect();return[r.left,r.top,r.right,r.bottom,h.top,m.left,m.right,Math.max(m.top,0),innerWidth,innerHeight,e.scrollHeight>e.clientHeight+1]}")
        assert await pg.locator('#foe.pin').is_visible(),f'a tap shows the card at {w}x{h}'; assert c[2]<x-s*.9 or c[0]>x+s*.9 or c[3]<y-s or c[1]>y+s,f'the card covers its foe at {w}x{h}: {c} {x} {y}'
        assert c[3]<=c[4] and c[0]>=c[5] and c[2]<=c[6] and c[1]>=c[7] and c[0]>=0 and c[2]<=c[8] and c[3]<=c[9],f'the card leaves the map or the screen, or covers the hint, at {w}x{h}: {c}'
        if w>h: assert c[2]<x or c[0]>x,f'the card must lie beside its foe at {w}x{h}: {c} {x}'
        if c[10]:# taller than the map: a finger on the card brings the intent into sight, and leaves it open
            tall+=1; X=(c[0]+c[2])/2; touch=lambda t,*Y:cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':X,'y':y} for y in Y]})
            await touch('touchStart',c[3]-12); [await touch('touchMove',c[3]-12-d) for d in(10,20,30,40,50)]; await touch('touchEnd'); await settle(pg); await pg.evaluate("()=>dispatchEvent(new Event('scroll'))")# the card is placed anew on every scroll
        i=await pg.evaluate("()=>{const c=document.querySelector('#foe').getBoundingClientRect(),i=document.querySelector('#foe .int').getBoundingClientRect();return i.top>=c.top-.5&&i.bottom<=c.bottom+.5}"); assert i and await pg.locator('#foe.pin').is_visible(),f'the intent line is out of reach at {w}x{h}'
        assert await wide(pg)<=0; await pg.screenshot(path=f'/tmp/hexdelve-s10_sideways_{w}x{h}.png')
    assert tall,'no card was taller than the map, so its scrolling was not checked'
# A card that is open while the map box is scrolled, by finger or wheel: wherever the box goes, also with the foe out of it on any side, the card stays inside the box and clear of the hint, and the page gains no sideways scroll. While its foe is in the box the card keeps off its hex
# One wordy foe stands in the first room, top left, and another with the cleric in the lowest room, so between them they leave the box on every side
# SWEEP scrolls the box through a grid of places and some near where it was, or stays put with once, and tells what went wrong where. n: how often the foe was out of the box on each side
SWEEP="""async([x,y,once])=>{const $=q=>document.querySelector(q),D=document.documentElement,m=$('#mapw'),c=$('#foe'),q=Math.sqrt(3),bad=[],seen={},n={left:0,right:0,up:0,down:0,all:0},mx=m.scrollWidth-m.clientWidth,my=m.scrollHeight-m.clientHeight,x0=m.scrollLeft,y0=m.scrollTop,ps=[[x0,y0]];
  if(!once){for(const a of[0,.25,.5,.75,1])for(const b of[0,.25,.5,.75,1])ps.push([a*mx,b*my]);for(const d of[-300,-150,150,300])ps.push([x0+d,y0],[x0,y0+d])}
  for(const p of ps){const u=m.scrollLeft,v=m.scrollTop;m.scrollTo(...p);if(m.scrollLeft!==u||m.scrollTop!==v)await new Promise(r=>{m.addEventListener('scroll',r,{once:true});setTimeout(r,500)});// the page has placed the card by then: it listens first
    const at=m.scrollLeft+','+m.scrollTop;if(seen[at])continue;seen[at]=1;n.all++;
    const r=c.getBoundingClientRect(),b=m.getBoundingClientRect(),k=$('#cv').getBoundingClientRect(),s=k.width/(1.8+q*26.5),X=k.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,Y=k.top+.9*s+s+1.5*s*y,T=Math.max(b.top,0),B=Math.min($('.hint').getBoundingClientRect().top,innerHeight),out={left:X<b.left,right:X>b.right,up:Y<T,down:Y>B},why=[];
    for(const d in out)if(out[d])n[d]++;
    if(c.hidden)why.push('the card is gone');
    else{if(r.left<b.left+7||r.right>b.right-7)why.push('the card leaves the map box sideways');if(r.top<T+7||r.bottom>B-7)why.push('the card leaves the map box upwards or downwards, or covers the hint');if(!Object.values(out).some(Boolean)&&!(r.right<X-s*.9||r.left>X+s*.9||r.bottom<Y-s||r.top>Y+s))why.push('the card covers its foe')}
    if(D.scrollWidth>D.clientWidth)why.push('the page scrolls sideways');// not innerWidth: a phone zooms out to show a page that got wider, and innerWidth grows with it
    if(why.length)bad.push(`map box at ${at}: ${why.join(', ')}. Card ${[r.left,r.top,r.right,r.bottom].map(Math.round)}, box ${[b.left,T,b.right,B].map(Math.round)}, foe ${[X,Y].map(Math.round)}, page ${D.scrollWidth} wide`)}
  return{bad,n}}"""
async def adrift(*pgs):
    S=await node("const S=%s,m=L.mapOf(S),a=m.rooms.map(r=>r.cells[0]).sort((a,b)=>b[1]-a[1])[0],n=L.cellsWithin(...a,1).filter(([x,y])=>m.t[I(x,y)]&&L.hd(x,y,...a)===1).sort((a,b)=>b[1]-a[1]),c=S.heroes[1];[c.x,c.y]=a;S.foes.push({...JSON.parse(JSON.stringify(S.foes[0])),id:'g',x:n[0][0],y:n[0][1]});console.log(JSON.stringify(S))"%json.dumps(await wordy())); out=dict(left=0,right=0,up=0,down=0)
    for pg in pgs:
        touch=await pg.evaluate("()=>matchMedia('(pointer:coarse)').matches"); size=await pg.evaluate("()=>innerWidth+'x'+innerHeight"); await load(pg,json.dumps(S))
        async def sweep(f,what,once=False):
            r=await pg.evaluate(SWEEP,[f['x'],f['y'],once]); [out.__setitem__(d,out[d]+r['n'][d]) for d in out]; assert not r['bad'],f"foe {f['id']} {what}, {len(r['bad'])} of {r['n']['all']} places: "+' | '.join(r['bad'][:3])
        for f in S['foes']:
            await pg.keyboard.press('Escape'); x,y,_=await pg.evaluate(CENTRE,[f['x'],f['y']]); await settle(pg); await (pg.touchscreen.tap(x,y) if touch else pg.mouse.click(x,y)); await settle(pg)
            if not touch: await pg.mouse.move(5,5); await settle(pg)
            assert await pg.locator(f'#foe.pin[data-f="{f["id"]}"]').is_visible(),f"no card of foe {f['id']} to scroll under at {size}"; await sweep(f,f'at {size}')
        if touch and size in('375x667','568x320'):# the page scrolled until the map is off the screen: no strip of the pinned card stays behind to take taps, and it is back with the map
            await pg.evaluate("()=>scrollTo(0,document.documentElement.scrollHeight)"); await settle(pg); r=await pg.evaluate("()=>{const c=document.querySelector('#foe'),m=document.querySelector('#mapw').getBoundingClientRect(),q=c.getBoundingClientRect(),e=document.elementFromPoint(q.left+q.width/2,Math.max(1,q.top+q.height/2));return{gone:m.bottom<=0,vis:getComputedStyle(c).visibility,hit:!!e&&c.contains(e)}}")
            assert r['gone'],f'the page does not scroll the map off the screen at {size}: {r}'; assert r['vis']=='hidden' and not r['hit'],f'a strip of the card stays on the page with the map out of sight: {r}'
            await pg.evaluate("()=>scrollTo(0,0)"); await settle(pg); assert await pg.locator('#foe.pin').is_visible(),'the card is back with the map'
            # the same with the focus on the card's close button, for each foe, upright (card above or below it) and sideways (card beside it, held at the top before 2026-12-30): the card keeps the focus but goes off the screen with the map, so no strip of it lies over the page (End turn)
            for e in S['foes']:
                await pg.keyboard.press('Escape'); x,y,_=await pg.evaluate(CENTRE,[e['x'],e['y']]); await settle(pg); await pg.touchscreen.tap(x,y); await settle(pg); assert await pg.locator(f'#foe.pin[data-f="{e["id"]}"]').is_visible(),f"no card of foe {e['id']} to focus at {size}"
                await pg.focus('#foex'); assert await pg.evaluate("()=>document.activeElement&&document.activeElement.id")=='foex',f"the close button of foe {e['id']}'s card does not take the focus at {size}"
                await pg.evaluate("()=>scrollTo(0,document.documentElement.scrollHeight)"); await settle(pg); r=await pg.evaluate("()=>{const c=document.querySelector('#foe'),m=document.querySelector('#mapw').getBoundingClientRect(),q=c.getBoundingClientRect(),e=document.elementFromPoint(q.left+q.width/2,15);return{gone:m.bottom<=0,card:[q.left,q.top,q.right,q.bottom].map(Math.round),h:innerHeight,vis:getComputedStyle(c).visibility,hit:!!e&&c.contains(e),fk:document.activeElement&&document.activeElement.id}}")
                assert r['gone'],f'the page does not scroll the map off the screen at {size}: {r}'; assert (r['card'][3]<=0 or r['card'][1]>=r['h'] or r['vis']=='hidden') and not r['hit'],f"a strip of foe {e['id']}'s focused card stays on the page with the map out of sight at {size}: {r}"; assert r['fk']=='foex',f"foe {e['id']}'s card lost the focus when the map went off the screen at {size}: {r}"
                await pg.evaluate("()=>scrollTo(0,0)"); await settle(pg); assert await pg.locator('#foe.pin').is_visible(),f"foe {e['id']}'s focused card is not back with the map at {size}"
            await pg.evaluate("()=>document.activeElement.blur()")
        if size=='568x320':# turned upright with the card open: the map goes to the picked hero, far from this foe
            await pg.set_viewport_size({'width':320,'height':568}); await settle(pg); await sweep(f,f'once turned from {size}',True)
    assert all(out.values()),f'the foe never left the box on every side, so not all was checked: {out}'
# One hero alone in a fight, set up further by js with S, m, h and out (what else to hand back) at hand
async def alone(cls,js):
    return await node("""const S=L.newState('solo','solo');S.solo=true;L.apply(S,'solo',{t:'add',cls:'%s',name:'Ilsa'});L.apply(S,'solo',{t:'start'});S.seed=S.lseed=S.useed=77;S.log=[];
      const m=L.mapOf(S),h=S.heroes[0],out={},gob=(id,[x,y])=>({id,kind:'goblin',x,y,hp:40,mhp:40,dmg:3,arm:0,awake:true,g:1,st:{}});S.loot=[];S.traps=[];S.seen='1'.repeat(W*H);S.mode='combat';S.round=1;S.ready={};h.ap=L.apMax(1);h.mp=h.mv;h.cd={};S.foes=[];
      %s
      S.tf=S.seed+':'+S.floor;
      console.log(JSON.stringify({S,...out}))"""%(cls,js))
# Bring hex x,y to the middle of the map box and onto the screen; where it is then, and the hex size
CENTRE="([x,y])=>{const c=document.querySelector('#cv'),m=document.querySelector('#mapw'),q=Math.sqrt(3),at=()=>{const r=c.getBoundingClientRect(),s=r.width/(1.8+q*26.5);return[r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,r.top+.9*s+s+1.5*s*y,s]};let [X,Y]=at(),b=m.getBoundingClientRect();m.scrollLeft+=X-(b.left+b.width/2);m.scrollTop+=Y-(b.top+b.height/2);[X,Y]=at();if(Y<0||Y>innerHeight-60)scrollBy(0,Y-innerHeight/2);return at()}"
# An area skill and a foe out of its reach, left of the hero, so the hex to aim at is on the side the card takes first: the card says to aim beside the foe and keeps off that hex, so one click or tap there casts. The keyboard cursor says the same, and at a hex in reach what the area does to each foe in it
async def aiming(*pgs):
    A=await alone('mage',"""let done=false;for(let i=0;i<W*H&&!done;i++){if(!m.t[i])continue;h.x=i%W;h.y=i/W|0;for(const c of L.cellsWithin(h.x,h.y,6,true)){if(c[0]>=h.x-2||!m.t[L.I(...c)]||!L.sees(m,h.x,h.y,...c))continue;S.foes=[gob('f',c)];const a=L.aimAt(S,h,'fireball',S.foes[0]);if(a&&(a[0]!==c[0]||a[1]!==c[1])){out.a=a;out.pre=L.previewTxt(S,h,'fireball',S.foes[0],a);done=true;break}}}""")
    S,(ax,ay),pre=A['S'],A['a'],A['pre']; f=S['foes'][0]; dealt=int(pre.split(' damage')[0].split()[-1])
    for pg in pgs:
        touch=await pg.evaluate("()=>matchMedia('(pointer:coarse)').matches"); size=await pg.evaluate("()=>innerWidth+'x'+innerHeight"); await load(pg,json.dumps(S))
        async def poke(x,y): await (pg.touchscreen.tap(x,y) if touch else pg.mouse.click(x,y)); await settle(pg)
        x,y,s=await pg.evaluate(CENTRE,[f['x'],f['y']]); await settle(pg); await poke(x,y); await (pg.tap if touch else pg.click)('[data-fk=skfireball]'); await settle(pg)
        await pg.evaluate(CENTRE,[f['x'],f['y']]); await pg.evaluate("()=>dispatchEvent(new Event('scroll'))"); await settle(pg); await pg.wait_for_timeout(450)
        assert pre+' Aim at a hex beside it.' in await pg.text_content('#foe .pre'),f'the card must tell where to aim at {size}'
        x,y,s=await pg.evaluate(CENTRE,[f['x'],f['y']]); u,v=await hexat(pg,ax,ay)
        c=await pg.evaluate("()=>{const r=document.querySelector('#foe').getBoundingClientRect();return[r.left,r.top,r.right,r.bottom]}")
        for X,Y in((x,y),(u,v)): assert c[2]<X-s*.9 or c[0]>X+s*.9 or c[3]<Y-s or c[1]>Y+s,f'the card covers the foe or the hex to aim at, at {size}: {c} {X} {Y}'
        assert 0<=v<=await pg.evaluate("innerHeight") and await pg.evaluate("([x,y])=>document.elementFromPoint(x,y)===document.querySelector('#cv')",[u,v]),f'the hex to aim at is not the map\'s at {size}'
        await pg.screenshot(path=f'/tmp/hexdelve-s11_aim_{size}.png'); await poke(u,v); T=await state(pg); assert T['foes'][0]['hp']==40-dealt and T['heroes'][0]['ap']==S['heroes'][0]['ap']-2,f'one {"tap" if touch else "click"} beside the foe casts at {size}'
    # by keys: F speaks what the card says, and a hex in reach tells each foe the area hits, three at most
    pg=pgs[0]; K=pg.keyboard; said=lambda:pg.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#sayhex').textContent.trim()),180))")
    await load(pg,json.dumps(S)); await pg.locator('#cv').focus(); await K.press('Home'); await K.press('2'); await K.press('f'); t=await said(); assert t==f'Goblin, 40 of 40 HP. {pre} Aim at a hex beside it.',t
    await K.press('Escape'); await K.press('Escape')
    B=await alone('mage',"""const v=()=>L.vis(S);let done=false;for(let i=0;i<W*H&&!done;i++){if(!m.t[i])continue;h.x=i%W;h.y=i/W|0;const V=v();for(const t of L.cellsWithin(h.x,h.y,5)){const n=L.cellsWithin(...t,1).filter(c=>m.t[L.I(...c)]&&V.has(L.I(...c))&&(c[0]!==h.x||c[1]!==h.y));
        if(L.hd(h.x,h.y,...t)<2||n.length<5||!L.validTarget(S,h,'fireball',...t))continue;S.foes=n.slice(0,5).map((c,k)=>Object.assign(gob('f'+k,c),{hp:20+k}));if(!S.foes.every(f=>v().has(L.I(f.x,f.y))))continue;out.t=t;out.say=S.foes.filter(f=>L.hd(f.x,f.y,...t)<=1).sort((a,b)=>L.hd(a.x,a.y,...t)-L.hd(b.x,b.y,...t)).slice(0,3).map(f=>L.previewTxt(S,h,'fireball',f,t,L.foeName(f)));done=true;break}}""")
    T=B['S']; h=T['heroes'][0]; await load(pg,json.dumps(T)); await pg.locator('#cv').focus(); await K.press('2'); await K.press('Home')# picking puts the cursor on a target, Home brings it back to the hero
    for n,(a,b) in((B['t'][1]-h['y'],('ArrowUp','ArrowDown')),(B['t'][0]-h['x'],('ArrowLeft','ArrowRight'))):
        for _ in range(abs(n)): await K.press(b if n>0 else a)
    t=await said(); assert 'In range for Fireball.' in t and all(p in t for p in B['say']) and t.endswith(' And 2 more.') and t.count(' damage')==3,t
# A rune that would bring a hero down in a fight says so: in the hint, on the keyboard line, and on the map in the colour of danger
async def runes(pg):
    for hp in(12,5):
        R=await alone('rogue',"""const c=m.rooms.slice().sort((a,b)=>b.cells.length-a.cells.length)[0].cells;h.x=c[c.length-1][0];h.y=c[c.length-1][1];const t=c.find(([x,y])=>L.hd(x,y,h.x,h.y)===3);S.traps=[L.I(...t)];
          const fc=c.filter(([x,y])=>L.hd(x,y,h.x,h.y)>=2&&L.hd(x,y,...t)>=2)[0];S.foes=[gob('f',fc)];h.hp=%d;out.t=t;out.n=L.runeHit(S,h)"""%hp)
        S,t,n=R['S'],R['t'],R['n']; down=n>=hp; await load(pg,json.dumps(S)); line=f'That would bring down Ilsa.'
        assert (line in await pg.text_content('#hint'))==down,await pg.text_content('#hint')
        x,y,s=await pg.evaluate(CENTRE,t); await pg.mouse.move(x,y); await settle(pg)
        red,orange=await pg.evaluate("([x,y,s])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),k=c.width/r.width,d=c.getContext('2d').getImageData((x-r.left-s*1.5)*k,(y-r.top-s*1.5)*k,s*3*k,s*k).data;let a=0,b=0;for(let i=0;i<d.length;i+=4){if(d[i]>240&&Math.abs(d[i+1]-79)<12&&Math.abs(d[i+2]-109)<12)a++;if(d[i]>240&&Math.abs(d[i+1]-176)<12&&Math.abs(d[i+2]-77)<12)b++}return[a,b]}",[x,y,s])
        assert (red>8 and orange<3) if down else (orange>8 and red<3),f'the mark over the rune at {hp} HP: {red} red, {orange} orange pixels'
        await pg.locator('#cv').focus(); await pg.keyboard.press('Home')
        for k,(a,b) in((t[1]-S['heroes'][0]['y'],('ArrowUp','ArrowDown')),(t[0]-S['heroes'][0]['x'],('ArrowLeft','ArrowRight'))):
            for _ in range(abs(k)): await pg.keyboard.press(b if k>0 else a)
        w=await pg.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#sayhex').textContent.trim()),180))"); assert f'Glowing rune, {n} damage to Ilsa.' in w and (line in w)==down,w
        await pg.screenshot(path=f'/tmp/hexdelve-s12_rune_{hp}hp.png')
# A window taken to a screen of another pixel ratio, at the same size: the map is drawn anew for that ratio, as on a page opened there
MQ="(()=>{const m=matchMedia.bind(window);window.__mq=[];window.matchMedia=q=>{const l=m(q);__mq.push(l);return l}})()"
async def ratio(open_):
    S=json.dumps(await fight()); pg=await open_(**dict(DESK,mock=MQ)); await load(pg,S); cdp=await pg.context.new_cdp_session(pg)
    for r in(2,1.5,3):
        await cdp.send('Emulation.setDeviceMetricsOverride',{'width':1280,'height':860,'deviceScaleFactor':r,'mobile':False}); await settle(pg)
        # Chromium does not tell a page of a ratio changed by emulation, though it does when a window goes to another screen. So the test tells it, on the list the page listens to
        q=await pg.evaluate("r=>{const l=__mq.filter(l=>l.media.includes('resolution')).pop();if(!l)return'';if(l.matches)return l.media;l.dispatchEvent(new Event('change'));return __mq.filter(l=>l.media.includes('resolution')).pop().media}",r); await settle(pg)
        assert q.replace(' ','')==f'(resolution:{r:g}dppx)',f'the page must listen for the next change: {q}'
        d=await pg.evaluate("()=>{const c=document.querySelector('#cv'),b=c.getBoundingClientRect();return[c.width/b.width,c.height/b.height]}"); assert all(abs(v-r)<.01 for v in d),f'backing store at ratio {r}: {d}'
        fresh=await open_(viewport=DESK['viewport'],device_scale_factor=r); await load(fresh,S); assert await look(pg)==await look(fresh),f'the map at ratio {r} differs from a page opened there'; await fresh.context.close()
    await pg.context.close()
# Small phones. A toast spans up to 90% of the screen (640px at most), so a long one takes two lines, not seven, and taps go through it to the chest panel under it. At 320px the party room's bars stay bars
LONG='Your last move was lost to a slow connection. Please make it again.'
async def small(pg,tiny):
    f=await save(geared=True); await load(pg,json.dumps(f['S'])); await click_cell(pg,f['c']['x'],f['c']['y']); assert not await pg.locator('#find').is_hidden(),'chest dialog missing'
    # a real toast() from the join form, then the longest text a toast says during play
    show=lambda m:pg.evaluate("m=>{document.querySelector('#joinc').value='x';document.querySelector('#joinf').dispatchEvent(new Event('submit',{cancelable:true}));const t=document.querySelector('#toast');if(m)toast(m,6e4);document.querySelector('#find').scrollTop=1e5;const r=t.getBoundingClientRect();return{hid:t.hidden,role:t.getAttribute('role'),txt:t.textContent,l:r.left,r:innerWidth-r.right,w:r.width,h:r.height,pe:getComputedStyle(t).pointerEvents}}",m)
    t=await show(''); assert not t['hid'] and t['role']=='status' and 'five letters' in t['txt'],t
    t=await show('Code copied.'); assert t['w']<150 and abs(t['l']-t['r'])<=1,f'a short toast stays small and centred: {t}'
    t=await show(LONG); assert t['w']>=300 and t['h']<=80 and abs(t['l']-t['r'])<=1,f'a long toast at 375px: {t}'; assert t['pe']=='none',f'the toast must let taps through: {t}'; await pg.screenshot(path='/tmp/hexdelve-toast_mobile.png')
    under=await pg.evaluate("()=>{const t=document.querySelector('#toast').getBoundingClientRect();return[...document.querySelectorAll('#find button')].map(b=>{const q=b.getBoundingClientRect(),x=(q.left+q.right)/2,y=(q.top+q.bottom)/2,e=document.elementFromPoint(x,y);return{fk:b.dataset.fk,x,y,hit:x>t.left&&x<t.right&&y>t.top&&y<t.bottom,gets:!!e&&b.contains(e)}}).filter(b=>b.hit)}")
    assert under and all(b['gets'] for b in under),f'buttons under the toast must take their own taps: {under}'
    b=next((b for b in under if b['fk']=='close'),None); assert b,f'the close button sits under the toast: {under}'
    await anew(pg); assert not await pg.locator('#toast').is_hidden(),'the toast went before the tap'; await pg.touchscreen.tap(b['x'],b['y']); await settle(pg); assert await pg.locator('#find').is_hidden(),'a tap on the toast must close the chest panel under it'
    # the party room at 320px: every bar is at least 60px and no text in a row is cut off
    await tiny.tap('#solo'); await tiny.tap('#addb'); await settle(tiny)
    r=await tiny.evaluate("()=>[...document.querySelectorAll('#scal .srow')].map(e=>({bar:e.querySelector('.sbar').getBoundingClientRect().width,cut:[...e.children].some(c=>c.scrollWidth>c.clientWidth+1||c.getBoundingClientRect().right>e.getBoundingClientRect().right+1)}))")
    assert len(r)==6 and all(x['bar']>=60 and not x['cut'] for x in r),f'scaling rows at 320px: {r}'; assert await wide(tiny)<=0,'the party room scrolls sideways at 320px'; await tiny.locator('#scal').screenshot(path='/tmp/hexdelve-scal_320.png')
BLOCKED="Object.defineProperty(window,'localStorage',{get(){throw new DOMException('no','SecurityError')}})"
DESK=dict(viewport={'width':1280,'height':860}); PHONE=dict(viewport={'width':375,'height':780},has_touch=True,is_mobile=True); SMALL=dict(viewport={'width':375,'height':780}); LOW=dict(viewport={'width':375,'height':667},has_touch=True,is_mobile=True); FLAT=dict(LOW,viewport={'width':667,'height':375})
# What only Chromium can run, and why. WebKit scrolls in whole pixels, so elsewhere 'the question must be on screen' allows one pixel
NOCDP="it drives Chromium's CDP"; SKIP={} if ENGINE=='chromium' else {'map follows, online':NOCDP,'a press midway':NOCDP,'foe card, phone sideways':NOCDP,'pixel ratio, no resize':NOCDP,'scrollbars':"it needs Chromium's --hide-scrollbars switch",'forced colours':"it reaches :focus-visible by focus() and a lone Shift press, which only Chromium counts as keyboard use",
  **({'one run, two tabs':"Playwright's WebKit delivers no storage events between file:// pages (over http it passes)"} if ENGINE=='webkit' else {})}
# Each section: what it runs, and the pages it gets. The slow ones first
SECTIONS={'keyboard':(keys,DESK,False),'keyboard, phone':(keys,PHONE,True),'map caches':(caches,DESK,DESK),'map edges':(edges,'open'),'loot':(loot,DESK,False),'loot, 375px':(loot,SMALL,True),'manners':(manners,DESK,dict(DESK,mock=MOCK)),'level-up':(level,DESK,False),'level-up, phone':(level,PHONE,True),
  'combat':(combat,DESK,False),'combat, phone':(combat,PHONE,True),'foe card':(inspector,DESK,False),'foe card, phone':(inspector,PHONE,True),'floors':(themes,DESK,False),'floors, phone':(themes,PHONE,True),'opening':(opening,DESK),'online':(online,dict(DESK,mock=MOCK)),'map follows':(camera,LOW,FLAT),'map follows, online':(company,dict(LOW,mock=MOCK)),'screens open at the top':(tops,FLAT),'double taps':(doubles,DESK,LOW),'heard':(heard,DESK),'a turned phone':(turned,LOW),'scrollbars':(bars,'open'),'giving up':(giveup,DESK,False),'giving up, phone':(giveup,LOW,True),'saved run':(saved,DESK,dict(DESK,mock=BLOCKED)),'one run, two tabs':(tabs,DESK),'forced colours':(forced,DESK),'a press midway':(midway,dict(DESK,mock=MOCK),dict(LOW,mock=MOCK),dict(DESK,mock=MOCK.replace('can:async()=>true','can:async()=>false'))),'odd saves':(oddsaves,DESK),'bag by keys':(bagkeys,DESK),'stairs':(stairs,DESK),'home and lobby, 375px':(narrow,PHONE),'a tap leaves no trail':(trail,PHONE),'foe card, phone sideways':(sideways,FLAT),'pixel ratio, no resize':(ratio,'open'),'aiming an area':(aiming,DESK,dict(DESK,viewport={'width':1024,'height':768},has_touch=True,is_mobile=True),FLAT,LOW),'runes that fell':(runes,DESK),'small phones: toast and party bars':(small,LOW,dict(LOW,viewport={'width':320,'height':568})),'foe card, map scrolled':(adrift,LOW,dict(LOW,viewport={'width':320,'height':568}),dict(LOW,viewport={'width':568,'height':320}),DESK),'focus clear of a panel':(clear,dict(viewport={'width':375,'height':667},mock=MOCK),dict(viewport={'width':375,'height':667}),dict(viewport={'width':740,'height':360}),DESK)}
async def main():
    t0=time.time(); errs=[]; bad=[]; pick=sys.argv[1:] or list(SECTIONS); gate=asyncio.Semaphore(1 if ENGINE=='firefox' else 6)# pages that share one Firefox take the window's activation from each other, and keys then do nothing
    skip=[n for n in pick if n in SKIP]; pick=[n for n in pick if n not in SKIP]
    for n in skip: print(f'skip {n}: {SKIP[n]}',flush=True)
    async with async_playwright() as p:
        b=await getattr(p,ENGINE).launch(); shown=None if ENGINE=='chromium' else b# a browser whose scrollbars take up room, as on Windows (a Chromium switch: elsewhere the same browser)
        async def page(mock=None,classic=False,**o):
            nonlocal shown
            if classic and not shown: shown=await p.chromium.launch(ignore_default_args=['--hide-scrollbars'])
            if ENGINE=='firefox': o.pop('is_mobile',None)
            pg=await (await (shown if classic else b).new_context(**o)).new_page(); pg.set_default_timeout(20000); pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.on('console',lambda m:errs.append('console: '+m.text+' '+(m.location or {}).get('url','')) if m.type=='error' and 'fonts.g' not in (m.location or {}).get('url','') else None)
            await pg.route('**/fonts.googleapis.com/**',lambda r:r.abort()); await pg.add_init_script(DICE); await pg.goto('about:blank')
            if mock: await pg.add_init_script(mock)
            await pg.goto(PAGE); await settle(pg); return pg
        async def one(n):
            async with gate:
                t=time.time(); f,*args=SECTIONS[n]; pgs=[]
                try:
                    for k,a in enumerate(args):
                        if a=='open': args[k]=page
                        elif isinstance(a,dict): args[k]=await page(**a); pgs.append(args[k])
                    await f(*args); print(f'ok  {n} ({time.time()-t:.0f} s)',flush=True)
                except Exception as e: bad.append(n); print(f'FAIL {n}: {type(e).__name__} {str(e)[:700]}\n'+''.join(traceback.format_tb(e.__traceback__)[1:4])[:1500],flush=True)
                for pg in pgs: await pg.context.close()
        await asyncio.gather(*[one(n) for n in pick]); await b.close()
        if shown and shown is not b: await shown.close()
    # Chromium's pageerror never reports this one, though the page's map box raises it on a desktop resize there too (BACKLOG 79): elsewhere it is named, not failed
    loop=[e for e in errs if ENGINE!='chromium' and 'ResizeObserver loop' in e]; errs=[e for e in errs if e not in loop]
    if loop: print(f'note: {len(loop)} x ResizeObserver loop, harmless (BACKLOG 79)')
    if errs: print('FAIL page errors: '+'; '.join(dict.fromkeys(errs)))
    if bad or errs: sys.exit('FAIL: '+', '.join(bad or ['page errors']))
    print(f'PASS: {len(pick)} sections on {ENGINE}, {len(skip)} skipped, no page errors, {time.time()-t0:.0f} s')
asyncio.run(main())

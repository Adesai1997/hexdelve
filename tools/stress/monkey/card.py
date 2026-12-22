# Where the foe card sits while the map box is scrolled under a pinned foe, at four sizes. Made for the monkey's find of 2026-12-21 (the card left the box and widened the page, fixed in d7bf372).
# Usage: python3 card.py   One 'before' line a size; a 'scroll' line only where the card leaves the map box or the page gets wider than the window. No scroll lines is the good outcome
import json
from playwright.sync_api import sync_playwright
import monkey
PAGE=monkey.PAGE; S=monkey.states()['nearwin'][1023%6]['S']
SETTLE="()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r))))"
M="()=>{const d=document.documentElement,c=document.querySelector('#foe'),r=c.getBoundingClientRect(),m=document.querySelector('#mapw').getBoundingClientRect();return{inner:innerWidth,sw:d.scrollWidth,cw:d.clientWidth,card:c.hidden?null:[Math.round(r.left),Math.round(r.right)],mapw:[Math.round(m.left),Math.round(m.right)],sl:document.querySelector('#mapw').scrollLeft}}"
FOE="()=>{const o=[],T=window.T,S=T.S(),G=T.G(),c=document.querySelector('#cv').getBoundingClientRect(),m=document.querySelector('#mapw').getBoundingClientRect();for(const f of S.foes.filter(f=>f.awake)){const[x,y]=G.c(f.x,f.y),X=c.left+x,Y=c.top+y;if(X>m.left+5&&X<m.right-5&&Y>m.top+5&&Y<Math.min(innerHeight,m.bottom)-70)o.push([X,Y])}return o}"
with sync_playwright() as p:
    br=p.chromium.launch()
    for name,w,h,touch,how in[('phone tap',375,667,True,'tap'),('phone key',375,667,True,'key'),('desktop 700 click',700,600,False,'tap'),('desktop 1280 click',1280,860,False,'tap')]:
        ctx=br.new_context(viewport=dict(width=w,height=h),has_touch=touch,is_mobile=touch); pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(PAGE); pg.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",json.dumps(S)); pg.goto('about:blank'); pg.goto(PAGE+'#solo'); pg.evaluate(SETTLE)
        if how=='key': pg.keyboard.press('f')
        else:
            pg.wait_for_timeout(700); ats=pg.evaluate(FOE)
            for at in ats:
                (pg.touchscreen.tap if touch else pg.mouse.click)(*at); pg.wait_for_timeout(500)
                if pg.evaluate("()=>!document.querySelector('#foe').hidden"): break
            if not touch: pg.mouse.move(5,5)
        pg.evaluate(SETTLE); a=pg.evaluate(M); out=[]
        for dx in(-150,-300,-600,150,300,600):
            pg.evaluate("x=>document.querySelector('#mapw').scrollBy(x,0)",dx); pg.evaluate(SETTLE); out.append((dx,pg.evaluate(M)))
        print(name,'before',a); [print('   scroll',dx,o) for dx,o in out if o['sw']>o['cw'] or (o['card'] and (o['card'][1]>o['mapw'][1]+1 or o['card'][0]<o['mapw'][0]-1))]; print('   errors',errs)
        ctx.close()
    br.close()

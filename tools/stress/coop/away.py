# Real time, no clock tricks: four players in a fight, one closes the tab for good. How long does each round take the others, and is the leaver ever marked away?
# Usage: python3 away.py   About 80 s. One line a round: how long the others wait for the button that ends the round without the leaver (about 20 s), and what away holds after it
import asyncio, json, sys, time
from lib import *
async def main():
    async with async_playwright() as p:
        B=await p.chromium.launch(); st=Store('fast',0,1); W=World(B,st,make_html()); names=['ann','bob','cat','dan']; c='awayx'
        for sd in range(1,60):
            pr=await asyncio.create_subprocess_exec('node',str(HERE/'stage.js'),','.join(names),str(sd),'40','1',stdout=asyncio.subprocess.PIPE); staged,_=await pr.communicate(); s=json.loads(staged)
            if s['mode']=='combat' and not any(h.get('down') for h in s['heroes']) and sum(f['hp'] for f in s['foes'] if f.get('awake'))>60: break
        for f in s['foes']: f['hp']=f['mhp']=f['mhp']+300  # a long fight
        for h in s['heroes']: h['hp']=h['mhp']=h['mhp']+300
        s.update(code=c,rev=10,f=0,did=[],at=int(time.time()*1000),away={}); st.put('g/'+c,s); P={}
        for w in names: P[w]=await W.page(w); await P[w].goto(URL+'#party-'+c); await until(lambda:P[w].evaluate("()=>!!window.T&&!!T.S()"),w,40)
        await P['dan'].context.close(); print('dan closed the tab; round',s['round'],flush=True); doc=lambda:st.docs['g/'+c]; rest=names[:3]
        for k in range(3):
            r0=doc()['round']; t0=time.time()
            for w in rest:
                pg=P[w]; await pg.click('[data-fk=end]'); await asyncio.sleep(.5)
                if await pg.locator('[data-fk=endyes]').count(): await pg.click('[data-fk=endyes]')
                await until(lambda:doc()['ready'].get(w),w+' end turn',20)
            t1=time.time(); note=await P['ann'].text_content('#turnbox'); await P['ann'].wait_for_selector('[data-fk=endnow]:not([disabled])',timeout=40000); t2=time.time(); await P['ann'].click('[data-fk=endnow]'); await until(lambda:doc()['round']!=r0 or doc()['mode']!='combat','round never ended',20); t3=time.time()
            print(f"round {r0}: all three ended their turns after {t1-t0:.1f} s; note: {note.strip()[-140:]!r}; button opened {t2-t1:.1f} s later; round over {t3-t2:.1f} s after the press; away now {doc()['away']}; mode {doc()['mode']} round {doc()['round']}",flush=True)
            if doc()['mode']!='combat': break
            await asyncio.sleep(1)
        print('page errors',W.errs); await B.close()
asyncio.run(main())

# Deterministic late-write scenarios on the mock store. No random faults, no load dependence: every fault is scripted and ordered by events.
# Usage: python3 det.py wipe|wipe2|mimic|ackrace [watch seconds]   Prints a time line and one RESULT line. Good: stuck 0.0 s, the store has a2, same content
# wipe, wipe2: two late writes of one move, the second lands on top of the put-back (found d7bf372). mimic: one late write under three watching players. ackrace: the late write lands before the retry's answer
import asyncio, json, sys, time
from lib import *
STEP="""async me=>{const S=T.S();if(!S)return{st:'nostate'};if(T.busy())return{st:'busy'};if(S.phase!=='play')return{st:S.phase};
 let a=BOT.bot(S,me);if(!a)return{st:'wait'};if(a.t==='end')a.r=S.round;window.__toasts.length=0;const rev=S.rev,ok=await T.act(a),S2=T.S();
 return{st:'act',a,ok,id:window.__lastId,toasts:[...window.__toasts],rev0:rev,rev:S2&&S2.rev,f:S2&&S2.f}}"""
T0=time.time(); say=lambda *a:print(f'{time.time()-T0:6.1f}',*a,flush=True)
async def party(B,names,profile='fast'):
    st=Store(profile,0.0,5); W=World(B,st,make_html()); pages={}
    for w in names: pages[w]=await W.page(w)
    a=pages[names[0]]; await a.goto(URL); await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online',30); await a.click('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); c=(await a.text_content('#lcode')).lower(); doc=lambda:st.docs.get('g/'+c)
    async def enter(w):
        pg=pages[w]
        if w!=names[0]: await pg.goto(URL+'#party-'+c); await until(lambda:pg.evaluate("c=>!!T.S()&&T.S().code===c",c),w+' could not open',40)
        ks=await pg.evaluate("()=>Object.keys(T.L.CL)"); await pg.click(f'.cls[data-k={ks[names.index(w)%len(ks)]}]'); await pg.fill('#hname',w.capitalize())
        for _ in range(12):
            if any(h['owner']==w for h in doc()['heroes']): break
            if await pg.evaluate("()=>!T.busy()"): await pg.click('#addb')
            await asyncio.sleep(.4)
    for w in names: await enter(w)
    await until(lambda:len(doc()['heroes'])==len(names),'heroes',30); await until(lambda:a.evaluate("()=>!T.busy()"),'busy',20); await a.click('#startb'); await until(lambda:doc()['phase']=='play','never started',30)
    for w in names: await until(lambda:pages[w].evaluate("()=>!!T.S()&&T.S().phase==='play'&&!T.busy()"),w+' not in play',20)
    return st,W,pages,c,doc
async def act(pg,who,want=True):
    for _ in range(40):
        r=await pg.evaluate(STEP,who)
        if r['st']=='act' and (r['ok'] or not want): return r
        await asyncio.sleep(.3)
    raise AssertionError(f'{who} cannot act: {r}')
async def watch(st,pages,doc,secs,live):
    """Every half second: what each page shows and what the store holds. Returns the seconds during which every page was ahead of the store with nobody about to put it back"""
    stuck=0; t=time.time(); last=None
    while time.time()-t<secs:
        d=doc(); row=[]; ahead=True; mending=False
        for w in live:
            v=await pages[w].evaluate("()=>T.dbg()"); row.append(f"{w} {v['S'][0]}/{v['S'][1]} back={v['back'] and v['back'][:2]} timer={int(v['backT'])} busy={int(v['busy'])} sure={int(v['sure'])}")
            ahead=ahead and (v['S'][1],v['S'][0])>(d['f'],d['rev']); mending=mending or v['busy'] or v['backT'] or bool(v['back'])
        line=f"store {d['rev']}/{d['f']} | "+' | '.join(row)+(' | ALL AHEAD, NOBODY MENDING' if ahead and not mending else '')
        if line!=last: say(line); last=line
        stuck=stuck+.5 if ahead and not mending else 0; await asyncio.sleep(.5)
    return stuck
async def main(case,secs):
    async with async_playwright() as p:
        B=await p.chromium.launch(); ev=lambda:asyncio.Event()
        if case in('wipe','wipe2'):
            # One player whose connection stalls twice. wipe: the other player's tab is closed. wipe2: the other player is there and watching
            st,W,pages,c,doc=await party(B,['ann','bob']); a=pages['ann']; live=['ann'] if case=='wipe' else ['ann','bob']
            if case=='wipe': await pages['bob'].close(); await asyncio.sleep(.3)
            r=await act(a,'ann'); say('a0 saved',r['rev'],r['f'])
            g1,g2,ga=ev(),ev(),ev(); st.fault('ann','set','gate',ev=g1); st.fault('ann','set','gate',ev=g2)
            say('a1: the first two writes of this move stall, the third goes through'); r=await act(a,'ann',False); say('a1',r['ok'],r['toasts'],'page',r['rev'],r['f'],'store',doc()['rev'],doc()['f'])
            r=await act(a,'ann'); say('a2 saved: page',r['rev'],r['f'],'store',doc()['rev'],doc()['f'],'a2 id',r['id']); a2=r['id']
            st.fault('ann','set','ack',ev=ga)   # the answer to the next write (the put-back) takes a quarter of a second longer
            g1.set(); await until(lambda:doc()['f']<r['f'],'L1 never landed'); say('late write 1 landed: store',doc()['rev'],doc()['f'],'has a2:',a2 in doc()['did'])
            fa=st.faults[-1]; await until(lambda:'ran' in fa,'no put-back write',10); say('put-back landed: store',doc()['rev'],doc()['f'],'has a2:',a2 in doc()['did'],'(its answer is on the way)')
            g2.set(); await until(lambda:doc()['f']<r['f'],'L2 never landed'); say('late write 2 landed on top: store',doc()['rev'],doc()['f'],'has a2:',a2 in doc()['did']); await asyncio.sleep(.25); ga.set(); say('the answer to the put-back arrives')
            s=await watch(st,pages,doc,secs,live); d=doc(); pa=await a.evaluate("()=>[T.S().rev,T.S().f,T.S().did]")
            say(f'RESULT {case}: stuck for {s:.1f} s at the end; store {d["rev"]}/{d["f"]} has a2: {a2 in d["did"]}; ann shows {pa[0]}/{pa[1]} has a2: {a2 in pa[2]}')
            if s>=20:
                await a.reload(); await until(lambda:a.evaluate("()=>!!window.T&&!!T.S()"),'reload',30); await asyncio.sleep(1.5); pa=await a.evaluate("()=>[T.S().rev,T.S().f,T.S().did,window.__toasts]"); say(f'ann reloads: now shows {pa[0]}/{pa[1]}, has a2: {a2 in pa[2]}, toasts {pa[3]}')
        elif case=='mimic':
            # The sighting as the numbers suggest it: one write stalls, the retry lands, the same player moves again, then the stalled write lands. Three players, all watching
            st,W,pages,c,doc=await party(B,['ann','bob','cat']); a=pages['ann']; g1=ev(); r=await act(a,'ann'); say('a0',r['rev'],r['f'])
            st.fault('ann','set','gate',ev=g1); r=await act(a,'ann',False); say('a1',r['ok'],r['toasts'],r['rev'],r['f']); r=await act(a,'ann'); say('a2',r['rev'],r['f'])
            for w in pages: await until(lambda:pages[w].evaluate("r=>T.S().rev===r",r['rev']),w+' behind',10)
            g1.set(); await until(lambda:doc()['f']<r['f'],'never landed'); say('late write landed: store',doc()['rev'],doc()['f']); s=await watch(st,pages,doc,secs,list(pages)); say(f'RESULT mimic: stuck {s:.1f} s; store {doc()["rev"]}/{doc()["f"]}')
        elif case=='ackrace':
            # One late write only. The retry's answer is slow, and the late write lands before it arrives
            st,W,pages,c,doc=await party(B,['ann','bob']); a=pages['ann']; await pages['bob'].close(); await asyncio.sleep(.3); g1,ga=ev(),ev(); r=await act(a,'ann'); say('a0',r['rev'],r['f'])
            st.fault('ann','set','gate',ev=g1); st.fault('ann','set','ack',ev=ga); fa=st.faults[-1]; t=asyncio.ensure_future(act(a,'ann',False)); await until(lambda:'ran' in fa,'retry never landed',20); say('retry landed: store',doc()['rev'],doc()['f'])
            g1.set(); await asyncio.sleep(.3); say('late write landed: store',doc()['rev'],doc()['f']); ga.set(); r=await t; say('a1',r['ok'],r['toasts'],r['rev'],r['f'])
            s=await watch(st,pages,doc,secs,['ann']); d=doc(); pa=await a.evaluate("()=>JSON.stringify({...T.S(),f:0,fx:0,at:0})"); say(f'RESULT ackrace: stuck {s:.1f} s; same content apart from f: {pa==json.dumps({**d,"f":0,"fx":0,"at":0},separators=(",",":"),ensure_ascii=False)}')
        errs=list(dict.fromkeys(W.errs)); say('page errors:',errs or 'none'); await B.close()
CASES=('wipe','wipe2','mimic','ackrace')
if len(sys.argv)<2 or sys.argv[1] not in CASES: sys.exit('Usage: python3 det.py '+'|'.join(CASES)+' [watch seconds]')
asyncio.run(main(sys.argv[1],float(sys.argv[2]) if len(sys.argv)>2 else 22))

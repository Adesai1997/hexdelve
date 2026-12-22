# Scripted cases on the mock store, second round (after d7bf372). Every fault is ordered by events, not by chance.
# Usage: python3 det2.py <case> [watch seconds]   Prints a time line and one RESULT line; read it against the comment of the case below
# gap, gapre, gapctl: a mate's move in the gap between a late first write and the second try (found 4abf59e, 4fd9bc5)   leave_late, leave_late_alone: Leave while an add is being saved
# rm_late, rm_start: the starter removes a hero during its owner's add or start   tabs2: one player in two tabs   reloadwin: a reload just after a late write landed
# fightsleep, sleep_get, sleep_set, sleep_acq, sleep_idle, sleep_perf: a phone that sleeps for three minutes
import asyncio, json, sys, time
from lib import *
STEP="""async me=>{const S=T.S();if(!S)return{st:'nostate'};if(T.busy())return{st:'busy'};if(S.phase!=='play')return{st:S.phase};
 let a=BOT.bot(S,me);if(!a)return{st:'wait'};if(a.t==='end')a.r=S.round;window.__toasts.length=0;const rev=S.rev,ok=await T.act(a),S2=T.S();
 return{st:'act',a,ok,id:window.__lastId,toasts:[...window.__toasts],rev0:rev,rev:S2&&S2.rev,f:S2&&S2.f}}"""
T0=time.time(); say=lambda *a:print(f'{time.time()-T0:6.1f}',*a,flush=True); ev=lambda:asyncio.Event()
async def room(B,names,profile='fast',start=True,heroes=None):
    st=Store(profile,0.0,5); W=World(B,st,make_html()); pages={}
    for w in names: pages[w]=await W.page(w)
    a=pages[names[0]]; await a.goto(URL); await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online',30); await a.click('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); c=(await a.text_content('#lcode')).lower(); doc=lambda:st.docs.get('g/'+c)
    async def enter(w):
        pg=pages[w]
        if w!=names[0]: await pg.goto(URL+'#party-'+c); await until(lambda:pg.evaluate("c=>!!T.S()&&T.S().code===c",c),w+' could not open',40)
        ks=await pg.evaluate("()=>Object.keys(T.L.CL)"); await pg.click(f'.cls[data-k={ks[names.index(w)%len(ks)]}]'); await pg.fill('#hname',w.capitalize())
        if heroes is not None and w not in heroes: return
        for _ in range(12):
            if any(h['owner']==w for h in doc()['heroes']): break
            if await pg.evaluate("()=>!T.busy()"): await pg.click('#addb')
            await asyncio.sleep(.4)
    for w in names: await enter(w)
    if start:
        await until(lambda:len(doc()['heroes'])==len(names),'heroes',30); await until(lambda:a.evaluate("()=>!T.busy()"),'busy',20); await a.click('#startb'); await until(lambda:doc()['phase']=='play','never started',30)
        for w in names: await until(lambda:pages[w].evaluate("()=>!!T.S()&&T.S().phase==='play'&&!T.busy()"),w+' not in play',20)
    else:
        for w in names: await until(lambda:pages[w].evaluate("()=>!!T.S()&&!T.busy()"),w+' busy',20)
    return st,W,pages,c,doc
async def act(pg,who,want=True,force=False):
    for _ in range(60):
        r=await pg.evaluate(STEP,who)
        if r['st']=='act' and (r['ok'] or not want): return r
        if r['st']=='wait' and force:
            try: await pg.evaluate("()=>window.__skip(121000)"); await pg.wait_for_selector('[data-fk=endnow]:not([disabled])',timeout=4000); await pg.click('[data-fk=endnow]'); await until(lambda:pg.evaluate("()=>!T.busy()"),'busy',20)
            except PWError: pass
        await asyncio.sleep(.3)
    raise AssertionError(f'{who} cannot act: {r}')
def differ(a,b): return sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
async def view(pg): return await pg.evaluate("()=>T.S()")
async def watch(st,pages,doc,secs,live):
    """Every half second: what each page shows and what the store holds. Returns the seconds at the end during which some page differed from the store with nobody about to mend it"""
    stuck=0; t=time.time(); last=None
    while time.time()-t<secs:
        d=doc(); row=[]; off=False; mending=False
        for w in live:
            v=await pages[w].evaluate("()=>({...T.dbg(),s:T.S()})"); ks=differ(v['s'],d) if v['s'] else ['no state']; row.append(f"{w} {v['S'] and v['S'][:2]} differs in {ks} back={v['back'] and v['back'][:2]} timer={int(v['backT'])} busy={int(v['busy'])}")
            off=off or bool(ks); mending=mending or v['busy'] or v['backT'] or bool(v['back'])
        line=f"store {d['rev']}/{d['f']} heroes {[(h['owner'],h['x'],h['y']) for h in d['heroes']]} | "+' | '.join(row)+(' | DIFFERENT, NOBODY MENDING' if off and not mending else '')
        if line!=last: say(line); last=line
        stuck=stuck+.5 if off and not mending else 0; await asyncio.sleep(.5)
    return stuck
async def idle(pg,t=30): await until(lambda:pg.evaluate("()=>!T.busy()"),'still busy',t)
async def same(doc,*pgs,t=12):
    async def ok():
        for p in pgs:
            if await view(p)!=doc(): return False
        return True
    try: await until(ok,'pages differ from the store',t); return True
    except AssertionError: return False
async def toasts(pg): return await pg.evaluate("()=>[...window.__toasts]")
async def main(case,secs):
    async with async_playwright() as p:
        B=await p.chromium.launch(); W=None
        if case in('gap','gapre','gapctl'):
            # Item 2. ann's first write is late. bob moves in the gap and closes his page. ann's second try lands on top of bob's move, its answer is slow, and the late write lands before the answer.
            # ann's listener is silent from bob's write until the late write has landed, while her calls go through (gap: the stream stalls; gapre: it ends with an error and the page listens again 2 s later)
            st,W,pages,c,doc=await room(B,['ann','bob']); a,b=pages['ann'],pages['bob']; path='g/'+c; r=await act(a,'ann'); say('a0 saved',r['rev'],r['f']); await same(doc,a,b)
            g1,ga,gb=ev(),ev(),ev(); st.fault('ann','set','gate',ev=g1); st.fault('ann','set','ack',ev=ga); fa=st.faults[-1]; base=json.loads(json.dumps(doc()))
            ta=asyncio.ensure_future(act(a,'ann',False)); await until(lambda:st.writing.get(('ann',path)),'ann’s write is not on its way',10); say('ann: first write of her move is on its way and stalls')
            if case=='gap': st.mute.add('ann'); say('ann’s listener goes silent (calls still work)')
            elif case=='gapre': st.fault('bob','set','gate',ev=gb)
            tb=asyncio.ensure_future(act(b,'bob'))
            if case=='gapre':
                await until(lambda:st.writing.get(('bob',path)),'bob’s write is not on its way',12); await asyncio.sleep(1.7); await st.end('ann','unavailable'); say('ann’s listener ends with an error; the page listens again in 2 s'); gb.set()
            rb=await tb; say('bob moved:',rb['a'],'ok',rb['ok'],'store',doc()['rev'],doc()['f']); wb=json.loads(json.dumps(doc())); await b.close(); say('bob closes his page')
            await until(lambda:'ran' in fa,'ann’s second try never landed',20); w2=json.loads(json.dumps(doc())); say('ann’s second try landed: store',w2['rev'],w2['f'],'(answer on its way)')
            g1.set(); await until(lambda:doc()['f']<w2['f'],'the late write never landed'); say('ann’s late first write landed on top: store',doc()['rev'],doc()['f'],'| differs from her second try in',differ(doc(),w2))
            if case=='gap': st.mute.discard('ann'); await asyncio.sleep(.3)
            elif case=='gapre': await until(lambda:any(x['who']=='ann' and x['path']==path and x.get('got') for x in st.subs),'ann never listened again',8); await asyncio.sleep(.2)
            else: await asyncio.sleep(.3)
            say('ann’s listener has handed her the store’s copy; now the answer arrives'); ga.set(); r=await ta; say('ann’s move:',r['a'],'ok',r['ok'],'toasts',r['toasts'],'page',r['rev'],r['f'])
            s=await watch(st,pages,doc,secs,['ann']); d=doc(); pa=await view(a); ks=differ(pa,d)
            bh=lambda S:[(h['x'],h['y'],h['mp']) for h in S['heroes'] if h['owner']=='bob']
            say(f'RESULT {case}: different with nobody mending for the last {s:.1f} s. Page and store differ in {ks}. bob’s hero: on ann’s page {bh(pa)}, in the store {bh(d)}, before his move {bh(base)}, after his move {bh(wb)}. bob’s move id in store: {rb["id"] in d["did"]}, on ann’s page: {rb["id"] in pa["did"]}. ann’s toasts {await toasts(a)}')
            if s>=20:
                await a.reload(); await until(lambda:a.evaluate("()=>!!window.T&&!!T.S()"),'reload',30); await asyncio.sleep(1.5); pa=await view(a); say(f'ann reloads: bob’s hero now {bh(pa)}; bob’s move id there: {rb["id"] in pa["did"]}; toasts {await toasts(a)}')
        elif case in('leave_late','leave_late_alone'):
            # Item 3a. bob adds a second hero; that write is late. He presses Leave while it is being saved. The late write lands after he is home
            st,W,pages,c,doc=await room(B,['ann','bob'],start=False); a,b=pages['ann'],pages['bob']; say('room:',[(h['owner'],h['name']) for h in doc()['heroes']])
            if case.endswith('alone'): await a.close(); await asyncio.sleep(.3)
            g1=ev(); st.fault('bob','set','gate',ev=g1); await b.fill('#hname','Second'); await b.click('#addb'); await until(lambda:st.writing.get(('bob','g/'+c)),'bob’s add is not on its way',10); t=time.time(); await b.click('#leave'); say('bob pressed Add (late write) and then Leave')
            await until(lambda:b.locator('#home').is_visible(),'bob never got home',30); say(f'bob is home after {time.time()-t:.1f} s; toasts {await toasts(b)}; store heroes {[(h["owner"],h["name"]) for h in doc()["heroes"]]} rev {doc()["rev"]} f {doc()["f"]}')
            g1.set(); await asyncio.sleep(.3); say('late add landed: store heroes',[(h['owner'],h['name']) for h in doc()['heroes']],doc()['rev'],doc()['f']); await asyncio.sleep(secs)
            back=await b.evaluate("()=>document.querySelector('#minebox').hidden?[]:[...document.querySelectorAll('#mine button')].map(b=>b.textContent)")
            say(f'RESULT {case}: after {secs:.0f} s the store has heroes {[(h["owner"],h["name"]) for h in doc()["heroes"]]} rev {doc()["rev"]} f {doc()["f"]}; bob’s home offers {back}; bob’s toasts {await toasts(b)}'+('' if case.endswith('alone') else f'; ann equals store: {await same(doc,a,t=3)}'))
        elif case=='rm_late':
            # Item 3b. bob adds a second hero and that write is late. ann, who started the party, removes his first hero meanwhile. bob's second try lands, then the late write (with the removed hero in it)
            st,W,pages,c,doc=await room(B,['ann','bob'],start=False); a,b=pages['ann'],pages['bob']; h1=next(h for h in doc()['heroes'] if h['owner']=='bob'); g1=ev(); st.fault('bob','set','gate',ev=g1)
            await b.fill('#hname','Second'); await b.click('#addb'); await until(lambda:st.writing.get(('bob','g/'+c)),'bob’s add is not on its way',10); say('bob’s add is on its way (late). ann removes his first hero')
            ok=await a.evaluate("([i,o])=>T.act({t:'rm',id:i,o})",[h1['id'],'bob']); say('ann’s remove:',ok,'toasts',await toasts(a),'store',[(h['owner'],h['name']) for h in doc()['heroes']]); await idle(b); say('bob’s add done: store',[(h['owner'],h['name']) for h in doc()['heroes']],'bob toasts',await toasts(b))
            g1.set(); await asyncio.sleep(.2); say('late write landed: store',[(h['owner'],h['name']) for h in doc()['heroes']],doc()['rev'],doc()['f']); eq=await same(doc,a,b,t=10); await asyncio.sleep(2)
            say(f'RESULT rm_late: store {[(h["owner"],h["name"]) for h in doc()["heroes"]]}; pages equal store: {eq and await same(doc,a,b,t=3)}; bob is told: {await b.text_content("#lout")!r} visible {await b.locator("#lout").is_visible()}; toasts ann {await toasts(a)} bob {await toasts(b)}')
        elif case=='rm_start':
            # Item 3b. bob presses Enter the dungeon; at the same instant ann removes his only hero. Ten rounds, each on a fresh room, the order left to chance
            for i in range(6):
                st,W,pages,c,doc=await room(B,['ann','bob'],start=False); a,b=pages['ann'],pages['bob']; h1=next(h for h in doc()['heroes'] if h['owner']=='bob')
                if i%2: st.fault('bob','get','slow',wait=.4)
                rs=await asyncio.gather(b.evaluate("()=>T.act({t:'start'})"),a.evaluate("([i,o])=>T.act({t:'rm',id:i,o})",[h1['id'],'bob'])); await idle(a); await idle(b); eq=await same(doc,a,b,t=10); d=doc()
                say(f'round {i}: start {rs[0]} remove {rs[1]} -> phase {d["phase"]} heroes {[h["owner"] for h in d["heroes"]]} equal {eq} toasts ann {await toasts(a)} bob {await toasts(b)} errors {W.errs}')
                assert eq and not W.errs and (rs[0] or rs[1]) and not(d['phase']=='play' and not d['heroes'])
                for pg in(a,b): await pg.context.close()
            say('RESULT rm_start: 6 rounds, always one consistent outcome')
        elif case=='tabs2':
            # Item 3c. ann in two tabs presses the same thing in both at the same instant, twenty times, with bob playing along
            st,W,pages,c,doc=await room(B,['ann','bob']); a,b=pages['ann'],pages['bob']; a2=await a.context.new_page(); W.wire(a2,'ann'); await a2.goto(URL+'#party-'+c); await until(lambda:a2.evaluate("()=>!!window.T&&!!T.S()&&T.S().phase==='play'"),'tab 2',20); n=dict(both=0,one=0,none=0); ids=[]; bad=[]
            for i in range(24):
                await asyncio.gather(idle(a),idle(a2),idle(b)); await same(doc,a,a2,b,t=10); d0=doc()
                if d0['phase']!='play': break
                rs=await asyncio.gather(a.evaluate(STEP,'ann'),a2.evaluate(STEP,'ann'),b.evaluate(STEP,'bob')); ra,rc=rs[0],rs[1]
                if ra['st']!='act' or rc['st']!='act':
                    if ra['st']=='wait' and rs[2]['st']=='wait': await b.evaluate("()=>window.__skip(21000)"); await asyncio.sleep(1.2); await b.evaluate("()=>{const e=document.querySelector('[data-fk=endnow]');if(e&&!e.disabled)e.click()}"); await asyncio.sleep(.5)
                    continue
                k=(ra['ok'],rc['ok']); n['both' if all(k) else 'one' if any(k) else 'none']+=1; ids+=[x['id'] for x in(ra,rc,rs[2]) if x['st']=='act' and x['ok']]
                await asyncio.gather(idle(a),idle(a2),idle(b)); eq=await same(doc,a,a2,b,t=10); d=doc(); chk=await a.evaluate("()=>{try{BOT.check(T.S(),null);return T.S().heroes.filter(h=>h.ap<0||h.mp<0||h.hp>h.mhp).map(h=>h.name)}catch(e){return [String(e)]}}")
                if not eq or chk or (ra['a']==rc['a'] and all(k) and ra['a']['t'] in('descend','pick','equip')): bad.append((i,ra['a'],k,eq,chk))
                say(f'{i}: ann {ra["a"]["t"]} tab1 {ra["ok"]} {ra["toasts"]} tab2 {rc["ok"]} {rc["toasts"]} same action {ra["a"]==rc["a"]} -> rev {d0["rev"]}->{d["rev"]} equal {eq}')
            ws=[x for x in st.writes]; lin,forks=lineage(ws); say(f'RESULT tabs2: {n}; ok ids missing from the history: {[i for i in ids if i not in lin]}; ids twice: {len(lin)-len(set(lin))}; trouble: {bad}')
        elif case=='reloadwin':
            # ann alone. One late write lands on top of her newer move; she reloads d seconds after it landed. Is the newer move still there?
            st,W,pages,c,doc=await room(B,['ann','bob']); a=pages['ann']; await pages['bob'].close(); await asyncio.sleep(.3); res=[]
            for d in(0.05,0.05,0.6,0.6,1.2,1.2,2.5,2.5):
                await a.evaluate("()=>{for(let i=0;i<50;i++)Math.random()}"); r=await act(a,'ann',True,True); await act(a,'ann',True,True); g1=ev(); st.fault('ann','set','gate',ev=g1); r1=await act(a,'ann',False); assert r1['st']=='act' and st.faults[-1]['times']==0; r2=await act(a,'ann',True,True); await idle(a); f2=doc()['f']
                g1.set(); await until(lambda:doc()['f']<f2,'never landed',10); await asyncio.sleep(d); await a.reload(); await until(lambda:a.evaluate("()=>!!window.T&&!!T.S()"),'reload',30); await asyncio.sleep(2.5); eq=await same(doc,a,t=5); kept=r2['id'] in doc()['did']; res.append((d,kept)); say(f'reload {d} s after the late write landed: newer move kept {kept}; page equals store {eq}; toasts after reload {await toasts(a)}')
            say('RESULT reloadwin:',res)
        elif case=='fightsleep':
            # Item 3d in a fight: ann acts, her phone sleeps, bob ends his turn and calls the round after two minutes (his clock moved on), ann wakes 3 minutes later and plays on
            st,W,pages,c,doc=await room(B,['ann','bob']); a,b=pages['ann'],pages['bob']
            for i in range(40):
                if doc()['mode']=='combat': break
                await act(a if i%2 else b,'ann' if i%2 else 'bob'); await asyncio.sleep(.2)
            assert doc()['mode']=='combat','no fight'; await idle(a); await idle(b); await same(doc,a,b); rd=doc()['round']; say('fight, round',rd,'ready',doc()['ready'])
            await a.evaluate("()=>window.__sleep('set')"); ta=asyncio.ensure_future(a.evaluate(STEP,'ann')); await until(lambda:a.evaluate("()=>window.__asleep()"),'ann never fell asleep',10); say('ann pressed and fell asleep as the answer to her write arrived')
            for _ in range(12):
                rb=await b.evaluate(STEP,'bob')
                if rb['st']=='wait': break
                await asyncio.sleep(.3)
            say('bob has ended his turn: ready',doc()['ready'],'round',doc()['round']); await b.evaluate("()=>window.__skip(121000)"); await b.wait_for_selector('[data-fk=endnow]:not([disabled])',timeout=8000); await b.click('[data-fk=endnow]'); await idle(b); await asyncio.sleep(.5); say('bob called the round: round',doc()['round'],'away',doc().get('away'),'bob toasts',await toasts(b))
            await a.evaluate("x=>window.__wake(x)",180000); r=await asyncio.wait_for(ta,40); say('ann wakes. her press:',r.get('a'),'ok',r.get('ok'),'toasts',r.get('toasts')); await idle(a,40); eq=await same(doc,a,b,t=15); say('pages equal store',eq,'round',doc()['round'],'away',doc().get('away'),'her move in history',r.get('id') in doc()['did'])
            r2=await act(a,'ann'); await idle(a); eq2=await same(doc,a,b,t=15); say(f'RESULT sleep_fight: equal on waking {eq}; her next move ok {r2["ok"]} {r2["toasts"]}; equal after {eq2}; away now {doc().get("away")}; ann toasts {await toasts(a)}')
        elif case.startswith('sleep'):
            # Item 3d. ann's phone sleeps for 3 minutes in the middle of her turn (Date.now() jumps by 180 s on waking; performance.now() stands still, or jumps too with sleep_perf)
            st,W,pages,c,doc=await room(B,['ann','bob']); a,b=pages['ann'],pages['bob']; r=await act(a,'ann'); await same(doc,a,b); d0=doc(); say('before: rev',d0['rev'],'mode',d0['mode'],'round',d0['round'])
            op={'sleep_get':'get','sleep_set':'set','sleep_acq':'acquire'}.get(case)
            if op:
                await a.evaluate("o=>window.__sleep(o)",op); ta=asyncio.ensure_future(a.evaluate(STEP,'ann')); await until(lambda:a.evaluate("()=>window.__asleep()"),'ann never fell asleep',10); say(f'ann pressed and fell asleep as the answer to her {op} arrived')
            else:
                ta=None; await a.evaluate("()=>window.__sleepnow()"); say('ann fell asleep between two presses')
            await asyncio.sleep(4.3); moved=[]
            for _ in range(3):
                rb=await act(b,'bob'); moved.append(rb['id'])
            say('bob moved three times while she slept: store rev',doc()['rev'],'mode',doc()['mode']); await idle(b)
            await a.evaluate("x=>window.__wake(x)",180000)
            if case=='sleep_perf': await a.evaluate("()=>window.__skip(180000)")
            say('ann wakes, 3 minutes later by her clock')
            if ta:
                r=await asyncio.wait_for(ta,40); say('her press:',r.get('a'),'ok',r.get('ok'),'toasts',r.get('toasts'))
            await idle(a,40); eq=await same(doc,a,b,t=15); d=doc(); say('after waking: pages equal store',eq,'rev',d['rev'],'bob’s moves kept:',all(i in d['did'] for i in moved),'ann toasts',await toasts(a),'net line',await a.evaluate("()=>document.querySelector('.net').textContent"))
            r2=await act(a,'ann'); rb=await act(b,'bob'); await idle(a); await idle(b); eq2=await same(doc,a,b,t=15)
            say(f'RESULT {case}: woke equal {eq}; her press {"n/a" if not ta else (r.get("ok"),r.get("toasts"))}; in history {("n/a" if not ta or not r.get("id") else r["id"] in doc()["did"])}; next moves ann {r2["ok"]} bob {rb["ok"]}; equal after {eq2}; away {doc().get("away")}')
        errs=list(dict.fromkeys(W.errs)) if W else []; say('page errors:',errs or 'none'); await B.close()
CASES=('gap','gapre','gapctl','leave_late','leave_late_alone','rm_late','rm_start','tabs2','reloadwin','fightsleep','sleep_get','sleep_set','sleep_acq','sleep_idle','sleep_perf')
if len(sys.argv)<2 or sys.argv[1] not in CASES: sys.exit('Usage: python3 det2.py '+'|'.join(CASES)+' [watch seconds]')
asyncio.run(main(sys.argv[1],float(sys.argv[2]) if len(sys.argv)>2 else 22))

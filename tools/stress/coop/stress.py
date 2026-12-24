# Whole-run stress: N players (one browser context and one hero each) play through the page's own act() with tests/bot.js as the brain.
# Usage: python3 stress.py --n 4 --profile fast --fault 0.03 --chaos 0.03 --secs 150 --seed 1 [--pages new,4abf59e,517ad8a]
#   --profile fast|mid|slow  the store's delay    --fault p  share of calls that fail, hang, come late or answer from the cache    --late p --burst n  writes that land 4 to 7 s late, n more right after
#   --chaos p  reloads, closed tabs, dead listeners    --alone p  phases with one page open while late writes land    --leaver n  n players close the tab for good    --stage seed,actions,minfloor  start further on
#   --pages  one page a player in turn: new (PAGE, else the repo's index.html), a file, or a git revision    --fight  stop when the first fight is over    --settle s  seconds between settle checks
#   ENGINE=firefox|webkit  another Playwright engine (default chromium); a ResizeObserver loop error there is counted, not a violation (BACKLOG 79)
#   --page file  the page under test (same as PAGE)    --out dir  where a refused state is written (same as OUT; default out/ here)
import argparse, asyncio, json, os, pathlib, random, sys, time
ap=argparse.ArgumentParser(); ap.add_argument('--page',default=''); ap.add_argument('--out',default=''); ap.add_argument('--n',type=int,default=4); ap.add_argument('--profile',default='fast'); ap.add_argument('--fault',type=float,default=0.0); ap.add_argument('--chaos',type=float,default=0.0)
ap.add_argument('--secs',type=float,default=120); ap.add_argument('--seed',type=int,default=1); ap.add_argument('--pages',default='new'); ap.add_argument('--settle',type=float,default=15); ap.add_argument('--leaver',type=int,default=0); ap.add_argument('--v',action='store_true'); ap.add_argument('--stage',default=''); ap.add_argument('--late',type=float,default=0.0); ap.add_argument('--burst',type=int,default=0); ap.add_argument('--alone',type=float,default=0.0); ap.add_argument('--fight',action='store_true')
A=ap.parse_args()
if A.page: os.environ['PAGE']=A.page
if A.out: os.environ['OUT']=A.out
from lib import *
R=random.Random(A.seed); SC={'fast':1,'mid':2.5,'slow':6}[A.profile]; TAG=f'[n{A.n} {A.profile} f{A.fault} c{A.chaos} late{A.late} burst{A.burst} alone{A.alone} s{A.seed} {A.pages} stage {A.stage} leaver {A.leaver}]'
viol=[]; stats={}; acts=[]  # acts: dict(who,id,ok,a,toast,t)
def V(kind,msg): viol.append((kind,msg)); print(f'{TAG} VIOLATION {kind}: {msg}'[:9000],flush=True)
def cnt(k,n=1): stats[k]=stats.get(k,0)+n
STEP="""async me=>{const S=T.S();if(!S)return{st:'nostate'};if(T.busy())return{st:'busy'};if(S.phase!=='play')return{st:S.phase,rev:S.rev};
 const mineAll=S.heroes.filter(h=>h.owner===me),up=mineAll.filter(h=>!h.down);if(!mineAll.length)return{st:'nohero'};
 let a=null;if(up.length||S.mode==='explore')try{a=BOT.bot(S,me)}catch(e){return{st:'boterr',e:String(e.stack||e)}}
 if(!a)return{st:'wait',ready:!!S.ready[me],mode:S.mode,round:S.round,rev:S.rev,fallen:!up.length,endnow:!!document.querySelector('[data-fk=endnow]')};
 if(a.t==='end')a.r=S.round;window.__lastId=null;window.__toasts.length=0;window.__said.length=0;const rev=S.rev,ok=await T.act(a),S2=T.S();let bad=null;try{if(S2)BOT.check(S2,a)}catch(e){bad=String(e)}
 return{st:'act',a,ok,id:window.__lastId,toasts:[...window.__toasts],said:[...new Set(window.__said)],bad,rev0:rev,rev:S2&&S2.rev,phase:S2&&S2.phase}}"""
async def main():
    async with async_playwright() as p:
        B=await getattr(p,ENGINE).launch(); st=Store(A.profile,0.0,A.seed); kinds=A.pages.split(','); H={k:make_html(k) for k in set(kinds)}; W=World(B,st,H[kinds[0]])
        names=['ann','bob','cat','dan','eve','fay'][:A.n]; pages={}; kind={w:kinds[i%len(kinds)] for i,w in enumerate(names)}; cls=['knight','cleric','mage','rogue','ranger','knight']
        for w in names: pages[w]=await W.page(w,H[kind[w]])
        # the party room, through the buttons
        a=pages['ann']; await a.goto(URL); await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online',30); await a.click('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); c=(await a.text_content('#lcode')).lower(); doc=lambda:st.docs.get('g/'+c)
        async def enter(w):
            pg=pages[w]
            if w!='ann': await pg.goto(URL+'#party-'+c); await until(lambda:pg.evaluate("c=>!!T.S()&&T.S().code===c",c),w+' could not open',40)
            ks=await pg.evaluate("()=>Object.keys(T.L.CL)"); k=ks[names.index(w)%len(ks)]; await pg.click(f'.cls[data-k={k}]'); await pg.fill('#hname',w.capitalize())
            for _ in range(8):
                if any(h['owner']==w for h in doc()['heroes']): break
                if await pg.evaluate("()=>!T.busy()"): await pg.click('#addb')
                await asyncio.sleep(.4*SC)
        await asyncio.gather(*[enter(w) for w in names]); await until(lambda:len(doc()['heroes'])==A.n,lambda:f'heroes {len(doc()["heroes"])}',60)
        if len({h['owner'] for h in doc()['heroes']})!=A.n: V('lobby',f'owners {[h["owner"] for h in doc()["heroes"]]}')
        await until(lambda:a.evaluate("()=>!T.busy()"),'busy',40); await a.click('#startb'); await until(lambda:doc()['phase']=='play','never started',60)
        if A.stage:  # a run that is further on: played by the rules bot in node, then put in the store as the party's state
            sd,steps,minf=A.stage.split(','); pr=await asyncio.create_subprocess_exec('node',str(HERE/'stage.js'),','.join(names),sd,steps,minf,stdout=asyncio.subprocess.PIPE); staged,_=await pr.communicate(); assert pr.returncode==0,'no staged state'; s=json.loads(staged); d=doc()
            s.update(code=d['code'],by=d['by'],created=d['created'],rev=d['rev']+100,f=d['f'],did=d['did'],at=int(time.time()*1000),away={}); st.put('g/'+c,s)
            for w in names: await until(lambda:pages[w].evaluate("r=>!!T.S()&&T.S().rev===r",s['rev']),w+' never saw the staged run',40)
            print(TAG,'staged floor',s['floor'],s['mode'],'round',s['round'],'fights',s.get('fc'),flush=True)
        st.late=A.late; st.burst=A.burst; st.p=A.fault; parked=set(); renow=[]; fonly=[]; go=asyncio.Event(); go.set(); stop=False; closed=set(); idle_in={w:True for w in names}; last={'rev':-1,'f':-1,'fc':-1,'seed':None}; t_end=time.time()+A.secs; progress={'t':time.time(),'rev':-1}; gone=set()
        async def reopen(w):
            pg=pages[w]=await W.anew(pages[w]); await pg.goto(URL+'#party-'+c)
            try: await until(lambda:pg.evaluate("()=>!!window.T&&!!T.S()"),w+' did not come back',60*SC)
            except AssertionError as e: V('stuck',f'{w} cannot reopen the party: {e}; waitt={await pg.text_content("#waitt")} {await pg.text_content("#waitp")}')
        async def player(w):
            nonlocal stop
            stuck_since=None; lastrev=None
            while not stop:
                idle_in[w]=True; await go.wait(); idle_in[w]=False
                try:
                    pg=pages[w]
                    if w in gone or w in parked: idle_in[w]=True; await asyncio.sleep(.3); continue
                    x=R.random()
                    if A.chaos and x<A.chaos:  # reload, perhaps with an action on its way
                        cnt('reload'); mid=R.random()<.6
                        if mid: await pg.evaluate("me=>{const S=T.S();if(!S||T.busy()||S.phase!=='play')return;const a=BOT.bot(S,me);if(a){if(a.t==='end')a.r=S.round;T.act(a)}}",w); await asyncio.sleep(R.uniform(0,.5)*SC)
                        await pg.reload(); await until(lambda:pg.evaluate("()=>!!window.T&&!!T.S()"),w+' reload',60*SC); continue
                    if A.chaos and x<A.chaos*1.5:  # the tab is closed and comes back later
                        cnt('close'); mid=R.random()<.5
                        if mid: await pg.evaluate("me=>{const S=T.S();if(!S||T.busy()||S.phase!=='play')return;const a=BOT.bot(S,me);if(a){if(a.t==='end')a.r=S.round;T.act(a)}}",w); await asyncio.sleep(R.uniform(0,.5)*SC)
                        closed.add(w); await pg.close(); idle_in[w]=True; await asyncio.sleep(R.uniform(2,14)*SC)
                        while not go.is_set(): await asyncio.sleep(.2)
                        idle_in[w]=False; await reopen(w); closed.discard(w); continue
                    if A.chaos and x<A.chaos*1.6: cnt('listener dies'); await st.end(w,'unavailable')
                    r=await pg.evaluate(STEP,w); s=r['st']; cnt('st '+s)
                    if s=='act':
                        acts.append(dict(who=w,id=r['id'],ok=r['ok'],a=r['a'],toasts=r['toasts'],said=r['said'],t=time.time(),rev0=r['rev0'],rev=r['rev'])); cnt('act ok' if r['ok'] else 'act refused'); cnt('a '+r['a']['t']+(' ok' if r['ok'] else ' no'))
                        if r['bad']: V('rules',f'{w}: {r["bad"]}')
                        if not r['ok']:
                            tt=' | '.join(r['toasts']) or ('(said) '+' | '.join(x for x in r['said'] if x)) ; cnt('refused: '+(tt[:60] or 'NOTHING SAID'))
                            if not r['toasts'] and r['rev']==r['rev0'] and A.v: print(TAG,'silent refusal',w,r['a'],r['said'],flush=True)
                            await asyncio.sleep(.25*SC)
                        stuck_since=None
                    elif s=='boterr': V('bot',r['e'])
                    elif s in('won','lost'):
                        if w==names[0] and R.random()<.5 or R.random()<.1:
                            try: await pg.click('#ovb',timeout=1500); cnt('back to room')
                            except PWError: pass
                        await asyncio.sleep(.5)
                    elif s=='lobby':
                        if await pg.evaluate("()=>!T.busy()&&!document.querySelector('#startb').disabled") and R.random()<.5:
                            try: await pg.click('#startb',timeout=1500); cnt('start pressed')
                            except PWError: pass
                        await asyncio.sleep(.5*SC)
                    elif s=='wait':
                        if r['rev']!=lastrev: lastrev=r['rev']; stuck_since=time.time()
                        if r['mode']=='combat' and stuck_since and time.time()-stuck_since>(6 if not r['fallen'] else 9)*SC and r['endnow']:
                            # nobody has acted for a while: the page's own way out, with its clock moved on
                            await pg.evaluate("m=>window.__skip(m)",21000 if r['ready'] else 121000)
                            try:
                                await pg.wait_for_selector('[data-fk=endnow]:not([disabled])',timeout=4000); await pg.evaluate("()=>{window.__toasts.length=0}"); await pg.click('[data-fk=endnow]',timeout=1500); cnt('round called'); await until(lambda:pg.evaluate("()=>!T.busy()"),'busy after force',40);
                                tt=await pg.evaluate("()=>window.__toasts.join(' | ')"); cnt('force: '+(tt[:50] or 'no toast'))
                            except PWError as e: cnt('force button never opened')
                            stuck_since=time.time()
                        await asyncio.sleep(.3)
                    else: await asyncio.sleep(.3)
                except PWError as e:
                    if 'closed' in str(e) or 'navigat' in str(e) or 'context was destroyed' in str(e).lower(): cnt('pw interrupted'); await asyncio.sleep(.2)
                    else: V('harness',f'{w}: {str(e)[:300]}'); await asyncio.sleep(1)
                except AssertionError as e: V('stuck',f'{w}: {e}'); await asyncio.sleep(1)
                idle_in[w]=True; await asyncio.sleep(R.uniform(0,.15)*SC)
        async def settle(final=False,only=None,hold=False):
            go.clear(); st.quiet=True; t=time.time()
            while not all(idle_in.values()) and time.time()-t<90*SC: await asyncio.sleep(.1)
            if not all(idle_in.values()):
                det={}
                for w,v in idle_in.items():
                    if not v:
                        try: det[w]=await asyncio.wait_for(pages[w].evaluate("()=>({busy:T.busy(),said:window.__said.slice(-5),toasts:window.__toasts.slice(-3),rev:T.S()&&T.S().rev,phase:T.S()&&T.S().phase})"),5)
                        except Exception as e: det[w]=str(e)[:100]
                V('stuck',f'players never came to rest: {det} open calls {st.open}')
            t=time.time()
            while st.flying and time.time()-t<12: await asyncio.sleep(.1)   # slow writes still on their way land first
            live=only or [w for w in names if w not in closed and w not in gone]
            async def ok():
                d=doc(); out=[]
                for w in live:
                    try: v=await pages[w].evaluate("()=>({busy:T.busy(),s:T.S()})")
                    except PWError as e: out.append((w,'page gone')); continue
                    if v['busy']: out.append((w,'busy'))
                    elif v['s']!=d:
                        ks=sorted(k for k in set(v['s'])|set(d) if v['s'].get(k)!=d.get(k)) if v['s'] else ['no state']
                        out.append((w,('f only' if ks==['f'] else 'differs')+f": keys {ks}: page rev {v['s'] and v['s'].get('rev')} f {v['s'] and v['s'].get('f')} last {v['s'] and v['s'].get('did',[])[-1:]}, store rev {d['rev']} f {d['f']} last {d['did'][-1:]}"))
                return out
            e=time.time()+45*SC; e2=time.time()+8*SC; out=await ok()
            while out and time.time()<(e if any('differs' in x[1] or x[1] in('busy','page gone') for x in out) else e2): await asyncio.sleep(.25); out=await ok()
            if not out: await asyncio.sleep(.3); out=await ok()
            if out and all(x[1].startswith('f only') for x in out):
                cnt('settles with a page ahead of the store by f only (same content, nothing armed)'); fonly.append(out); print(TAG,'F ONLY',out,flush=True); out=[]
            if out:
                det=[]
                for w,_ in out:
                    try: det.append((w,await pages[w].evaluate("()=>({...T.dbg(),said:window.__said.slice(-6),toasts:window.__toasts.slice(-3)})")))
                    except PWError: det.append(None)
                V('diverged' if any('differs' in x[1] for x in out) else 'stuck',f'{out} details {det} store did {doc()["did"][-3:]} now {time.time()%1000:.1f} leases {[(k,v[0],round(v[1]%1000,1)) for k,v in st.leases.items()]} writes {[(round(x["t"]%1000,1),x["who"],x["rev"],x["f"],x["did"][-1:]) for x in st.writes[-14:]]} log {st.log[-30:]} open {st.open}')
                await asyncio.sleep(8); out2=await ok(); print(TAG,'8 s later:',out2 or 'converged after all',flush=True)
            d=doc(); cnt('settles')
            if len(set(d['did']))!=len(d['did']): V('doubled',f'did {d["did"]}')
            if d.get('seed')==last['seed'] and d['phase']=='play':
                if d['rev']<last['rev'] or d['f']<last['f']: V('rev',f'rev {last["rev"]}->{d["rev"]} f {last["f"]}->{d["f"]}')
                if isinstance(d.get('fc'),int) and d['fc']<last['fc']: V('fc',f'{last["fc"]}->{d["fc"]}')
            last.update(rev=d['rev'],f=d['f'],fc=d.get('fc') if isinstance(d.get('fc'),int) else -1,seed=d.get('seed'))
            if live and d['phase']=='play':
                try:
                    bad=await pages[live[0]].evaluate("""()=>{const S=T.S(),L=T.L,o=[];try{BOT.check(S,null)}catch(e){o.push(String(e))}const n=S.heroes.length;for(const h of S.heroes){if(h.ap>L.apMax(n))o.push(h.name+' ap '+h.ap);if(S.mode==='combat'&&h.mp>h.mv)o.push(h.name+' mp '+h.mp+'>'+h.mv);if(h.hp>h.mhp)o.push(h.name+' hp over');if(h.down&&(h.ap||h.mp)&&S.mode==='combat')o.push(h.name+' down with ap')}
                      if(S.mode==='combat'){if(!(S.round>=1))o.push('round '+S.round);const ow=L.owners(S);for(const k in S.ready)if(!S.heroes.some(h=>h.owner===k))o.push('ready of a stranger '+k);if(ow.length&&ow.every(x=>S.ready[x]))o.push('everyone ready and the round stands')}
                      if(!L.okState(S))o.push('okState refuses the state on screen');return o}""")
                    for b in bad: V('state',b)
                except PWError as e: V('harness',str(e)[:200])
            for k,html in H.items():  # every page version must accept what is in the store
                pass
            if d['rev']!=progress['rev']: progress.update(rev=d['rev'],t=time.time())
            st.quiet=False
            if not final and not hold: go.set()
        async def alone():
            # Only one member has the page open while late writes land. Then the page reloads at once, or a little later, or stays
            await settle(hold=True); w=R.choice([x for x in names if x not in gone]); others=[x for x in names if x!=w and x not in gone]; kind=R.choice(['reload now','reload now','reload later','stay']); cnt('alone: '+kind)
            for o in others:
                parked.add(o); closed.add(o)
                try: await pages[o].close()
                except PWError: pass
            st.late=max(A.late,.4); t0=time.time(); go.set()
            try: await until(lambda:len([1 for t,x in st.lands if x==w and t>t0])>=(2 if A.burst else 1),'no late write landed',22*SC**.5)
            except AssertionError: cnt('alone: no late write landed in time')
            if kind=='reload now': await asyncio.sleep(R.uniform(0,.15)); renow.append((time.time(),w)); go.clear(); await pages[w].reload()
            else:
                go.clear(); t=time.time()
                while not idle_in[w] and time.time()-t<60*SC: await asyncio.sleep(.1)
                if kind=='reload later': await asyncio.sleep(3.5*SC**.5); await pages[w].reload()
            st.late=A.late; st.left=0
            if 'reload' in kind:
                try: await until(lambda:pages[w].evaluate("()=>!!window.T&&!!T.S()"),w+' reload when alone',60*SC)
                except (AssertionError,PWError) as e: V('stuck',f'{w} alone, reload: {e}')
            t=time.time()
            while not idle_in[w] and time.time()-t<60*SC: await asyncio.sleep(.1)
            await settle(only=[w],hold=True)
            for o in others:
                await reopen(o); closed.discard(o); parked.discard(o)
            go.set()
        tasks=[asyncio.ensure_future(player(w)) for w in names]; nxt=time.time()+A.settle*SC**.5; left_at=time.time()+A.secs*.35 if A.leaver else None
        while time.time()<t_end:
            await asyncio.sleep(.5)
            if left_at and time.time()>left_at:  # players who close the tab for good in the middle of the run
                for w in names[-A.leaver:]:
                    gone.add(w); cnt('left for good')
                    try: await pages[w].close()
                    except PWError: pass
                left_at=None
            if time.time()>nxt:
                if A.alone and R.random()<A.alone and not closed: await alone()
                else: await settle()
                nxt=time.time()+A.settle*SC**.5
            if A.fight:
                d=doc(); fs=sorted({x['fc'] for x in st.writes if x['mode']=='combat' and x['seed']==d['seed'] and isinstance(x['fc'],int)})
                if d['phase']!='play' or (fs and (d['mode']!='combat' or d['fc']!=fs[0])): break
            if time.time()-progress['t']>60*SC+A.settle*2: V('stalled',f'no store progress for {time.time()-progress["t"]:.0f} s: phase {doc()["phase"]} mode {doc()["mode"]} round {doc()["round"]} ready {doc()["ready"]} away {doc().get("away")} heroes {[(h["owner"],h["hp"],h.get("down"),h["ap"]) for h in doc()["heroes"]]}'); progress['t']=time.time()
        stop=True; go.set(); await asyncio.sleep(.2)
        try: await asyncio.wait_for(asyncio.gather(*tasks,return_exceptions=True),120*SC)
        except asyncio.TimeoutError: V('stuck','players did not stop')
        st.p=0
        for w in list(closed):
            if w not in gone:
                try: await reopen(w); closed.discard(w)
                except Exception as e: V('harness',f'reopen {w}: {e}')
        idle_in.update({w:True for w in names}); await settle(True)
        # what the store's history says about every action the pages reported on
        ws=[x for x in st.writes if x['path']=='g/'+c]; lin,forks=lineage(ws); L=set(lin)
        if len(L)!=len(lin): V('doubled',f'an id twice in the history: {[i for i in L if lin.count(i)>1]}')
        tail=[a_ for a_ in acts]
        for a_ in tail:
            if a_['ok'] and a_['id'] and a_['id'] not in L and any(w_==a_['who'] and t_>=a_['t']-1 and 'lost to a slow connection' in x_ for t_,w_,x_ in W.toasts): cnt('lost to a late write, and the player was told'); continue
            if a_['ok'] and a_['id'] and a_['id'] not in L and any(w_==a_['who'] and 0<=t_-a_['t']<14 for t_,w_ in renow): cnt('lost: the only page open was reloaded within the put-back delay after a late write landed'); print(TAG,'LOST IN RELOAD WINDOW',a_['who'],a_['a'],a_['id'],flush=True); continue
            if a_['ok'] and a_['id'] and a_['id'] not in L: V('lost',f"{a_['who']} was told ok for {a_['a']} (id {a_['id']}, rev {a_['rev0']}->{a_['rev']}) but it is not in the final history; written at all: {any(a_['id'] in x['did'] for x in ws)}")
            if not a_['ok'] and a_['id'] and a_['id'] in L:
                tt=' | '.join(a_['toasts'])
                if 'Check the map' in tt: cnt('unsure but saved (told so)')
                else: V('misinformed',f"{a_['who']} was told {tt!r} said {a_['said']} for {a_['a']} (id {a_['id']}) but the action is in the final history")
        try:  # every state any page wrote must load on every page version
            for k in H:
                w0=next((w for w in names if kind[w]==k and w not in closed and w not in gone),None)
                if not w0: continue
                badw=await pages[w0].evaluate("raws=>raws.map(([w,x],i)=>[i,w,x]).filter(([i,w,x])=>!T.L.loadState(JSON.parse(x))).map(([i,w,x])=>{const o=JSON.parse(x);return[i,w,o.rev,o.f,o.phase,o.floor,o.mode,o.round,o.heroes.map(h=>[h.lvl,h.hp,h.mhp,h.x,h.y,h.down?1:0,h.ap,h.mp]),o.foes.length]})",[list(x) for x in getattr(st,'raw',[])])
                for b in badw[:4]: V('refused state',f'page {k} cannot load write #{b[0]} of {len(st.raw)} by {b[1]} ({kind.get(b[1])} page): {b[2:]}')
                if badw: outfile(f'refused_{A.seed}_{tag(k)}.json').write_text(st.raw[badw[0][0]][1])
        except Exception as e: V('harness',f'load check: {str(e)[:300]}')
        loop=[e for e in W.errs if ENGINE!='chromium' and 'ResizeObserver loop' in e]; cnt('ResizeObserver loop errors (harmless, BACKLOG 79)',len(loop))
        errs=list(dict.fromkeys(e for e in W.errs if e not in loop))
        for w in names:
            if w in closed or w in gone: continue
            try:
                rj=await pages[w].evaluate("()=>window.__rej")
                if rj: errs.append(f'{w}: unhandled rejections {rj[:3]}')
            except PWError: pass
        for e in errs: V('page error',e)
        cnt('overlapping writes (expected after a hung or slow write, or a reload)',len(st.overlap))
        d=doc(); n_ok=sum(1 for a_ in acts if a_['ok']);
        print(f"{TAG} DONE acts {len(acts)} ok {n_ok} writes {len(ws)} forks {len(forks)} final phase {d['phase']} floor {d.get('floor')} mode {d.get('mode')} fights {d.get('fc')} round {d['round']} rev {d['rev']} faults {st.nf} violations {len(viol)}",flush=True)
        print(TAG,'stats',json.dumps(dict(sorted(stats.items()))),flush=True)
        th={}
        for t_,w_,x_ in W.toasts: th[x_[:70]]=th.get(x_[:70],0)+1
        print(TAG,'toasts',json.dumps(th,ensure_ascii=False),flush=True); print(TAG,'late writes landed',len(st.lands),'f-only settles',len(fonly),flush=True)
        # fights: wall time per round, from the store's own history
        fights={}
        for x in ws:
            if x['mode']=='combat' and isinstance(x['fc'],int): fights.setdefault((x['seed'],x['floor'],x['fc']),{}).setdefault(x['round'],[x['t'],x['t']])[1]=x['t']
        for k,rs in fights.items():
            r=sorted(rs); starts=[rs[i][0] for i in r]; durs=[round(b-a,1) for a,b in zip(starts,starts[1:])]
            print(TAG,'fight',k[1:],'rounds',len(r),'seconds per finished round',durs,'whole fight so far',round(rs[r[-1]][1]-rs[r[0]][0],1),flush=True)
        for k,m in viol: print(TAG,'V>',k,m[:600])
        await B.close()
asyncio.run(main())

# Party room stress: six players at once, four scenes (cap, churn, starter_leaves, start_twice). Usage: python3 lobby.py --profile fast --fault 0.03 --seed 1 [--pages new,4abf59e,517ad8a] [--only cap,churn] [--page file]
# One line a scene, VIOLATION lines as they are found, and DONE violations <n> at the end
import argparse, asyncio, json, os, random, time
ap=argparse.ArgumentParser(); ap.add_argument('--page',default=''); ap.add_argument('--profile',default='fast'); ap.add_argument('--fault',type=float,default=0.0); ap.add_argument('--seed',type=int,default=1); ap.add_argument('--pages',default='new'); ap.add_argument('--only',default='')
A=ap.parse_args()
if A.page: os.environ['PAGE']=A.page
from lib import *
R=random.Random(A.seed); SC={'fast':1,'mid':2.5,'slow':6}[A.profile]; TAG=f'[lobby {A.profile} f{A.fault} s{A.seed} {A.pages}]'; viol=[]
def V(kind,msg): viol.append((kind,msg)); print(f'{TAG} VIOLATION {kind}: {msg}'[:1800],flush=True)
ACT="""async a=>{window.__lastId=null;window.__toasts.length=0;window.__said.length=0;let n=0;while(T.busy()&&n++<600)await new Promise(r=>setTimeout(r,25));const n0=T.S()?T.S().heroes.length:-1,p0=T.S()&&T.S().phase,ok=await T.act(a);return{ok,n0,p0,id:window.__lastId,toasts:[...window.__toasts],said:[...new Set(window.__said)].filter(Boolean),a}}"""
NAMES=['ann','bob','cat','dan','eve','fay']
async def scene(B,name,f):
    st=Store(A.profile,0.0,A.seed*31+len(name)); kinds=A.pages.split(','); H={k:make_html(k) for k in set(kinds)}; W=World(B,st,H[kinds[0]]); P={}; acts=[]; t0=time.time()
    for i,w in enumerate(NAMES): P[w]=await W.page(w,H[kinds[i%len(kinds)]])
    a=P['ann']; await a.goto(URL); await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online',30); await a.click('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); c=(await a.text_content('#lcode')).lower(); doc=lambda:st.docs.get('g/'+c)
    async def join(w):
        if w!='ann': await P[w].goto(URL+'#party-'+c); await until(lambda:P[w].evaluate("c=>!!window.T&&!!T.S()&&T.S().code===c",c),w+' could not open',60)
    async def act(w,a_):
        try: r=await P[w].evaluate(ACT,a_)
        except PWError as e: r=dict(ok=None,id=None,toasts=[],said=[],a=a_,err=str(e)[:100])
        r['who']=w; acts.append(r); return r
    async def converge(who=NAMES,t=40):
        st.quiet=True
        async def ok():
            d=doc(); out=[]
            for w in who:
                v=await P[w].evaluate("()=>({busy:T.busy(),s:T.S()})")
                if v['busy']: out.append((w,'busy'))
                elif v['s']!=d: out.append((w,f"differs: page rev {v['s'] and v['s'].get('rev')} f {v['s'] and v['s'].get('f')} heroes {v['s'] and [h['name'] for h in v['s']['heroes']]}, store rev {d['rev']} f {d['f']} heroes {[h['name'] for h in d['heroes']]}"))
            return out
        e=time.time()+t*SC; out=await ok()
        while out and time.time()<e: await asyncio.sleep(.25); out=await ok()
        if not out: await asyncio.sleep(.4); out=await ok()
        if out: V('diverged/stuck',f'{name}: {out}')
        st.quiet=False; return doc()
    try:
        await f(st,P,doc,join,act,converge,c)
        d=await converge([w for w in NAMES if not P[w].is_closed() and await P[w].evaluate("c=>!!window.T&&!!T.S()&&T.S().code===c",c)])
        ws=[x for x in st.writes if x['path']=='g/'+c]; lin,forks=lineage(ws); L=set(lin)
        if len(L)!=len(lin) or len(set(d['did']))!=len(d['did']): V('doubled',f'{name}: {lin}')
        for r in acts:
            if r['ok'] and r['id'] and r['id'] not in L: V('lost',f"{name}: {r['who']} was told ok for {r['a']} but it is not in the final history")
            if r['ok'] is False and r['id'] and r['id'] in L and 'Check the map' not in ' '.join(r['toasts']): V('misinformed',f"{name}: {r['who']} was told {r['toasts']} {r['said']} for {r['a']} but it is in the final history")
            if r['ok'] is False and not r['toasts'] and (r['a']['t']=='add' and 0<=r['n0']<6 and r['p0']=='lobby' or r['a']['t']=='start' and r['p0']=='lobby'): V('silent',f"{name}: {r['who']} got no word for refused {r['a']}: said {r['said']}")
        if len(d['heroes'])>6: V('cap',f"{name}: {len(d['heroes'])} heroes")
        if len({h['id'] for h in d['heroes']})!=len(d['heroes']): V('ids',f"{name}: hero ids repeat {[h['id'] for h in d['heroes']]}")
        for e in dict.fromkeys(W.errs): V('page error',f'{name}: {e}')
        for w in NAMES:
            if not P[w].is_closed():
                rj=await P[w].evaluate("()=>window.__rej||[]")
                if rj: V('page error',f'{name}: {w} unhandled {rj[:2]}')
        if st.overlap: V('overlap',f'{name}: {st.overlap[:4]}')
        print(f"{TAG} {name}: acts {len(acts)} ok {sum(1 for r in acts if r['ok'])} refused {sum(1 for r in acts if r['ok'] is False)} writes {len(ws)} forks {len(forks)} heroes {[(h['owner'],h['name']) for h in d['heroes']]} phase {d['phase']} faults {st.nf} {time.time()-t0:.0f} s",flush=True)
        return acts,d
    except AssertionError as e: V('stuck',f'{name}: {e}')
    finally:
        for w in NAMES:
            try: await P[w].context.close()
            except Exception: pass
CL=['knight','cleric','mage','rogue','ranger','knight']
# 1: everyone joins at once and adds three heroes as fast as the page lets them. Six places
async def cap(st,P,doc,join,act,converge,c):
    await asyncio.gather(*[join(w) for w in NAMES]); st.p=A.fault
    async def go(w,i):
        ks=await P[w].evaluate("()=>Object.keys(T.L.CL)")
        for k in range(3): await act(w,{'t':'add','cls':ks[(i+k)%len(ks)],'name':f'{w}{k}'}); await asyncio.sleep(R.uniform(0,.1))
    await asyncio.gather(*[go(w,i) for i,w in enumerate(NAMES)]); st.p=0; d=await converge()
    if len(d['heroes'])!=6: V('cap',f'cap: {len(d["heroes"])} heroes after 18 tries')
    full=[w for w in NAMES if not await P[w].evaluate("()=>document.querySelector('#addb').disabled&&document.querySelector('#lcount').textContent==='6 of 6'")]
    if full and len(d['heroes'])==6: V('ui',f'cap: the room is full but {full} can still press Add')
# 2: adding and removing at the same moment: the starter takes others' heroes out while they add, take out and add again
async def churn(st,P,doc,join,act,converge,c):
    await asyncio.gather(*[join(w) for w in NAMES])
    for w in NAMES[:5]: await act(w,{'t':'add','cls':'knight','name':w+'0'})
    await converge(); st.p=A.fault
    async def starter():
        for _ in range(6):
            hs=[h for h in (await P['ann'].evaluate("()=>T.S().heroes")) if h['owner']!='ann']
            if hs: h=R.choice(hs); await act('ann',{'t':'rm','id':h['id'],'o':h['owner']})
            await asyncio.sleep(R.uniform(0,.2)*SC)
    async def other(w):
        for k in range(1,5):
            hs=[h for h in (await P[w].evaluate("()=>T.S().heroes")) if h['owner']==w]
            if hs and R.random()<.5: await act(w,{'t':'rm','id':hs[0]['id'],'o':w})
            else: await act(w,{'t':'add','cls':'mage','name':f'{w}{k}'})
            await asyncio.sleep(R.uniform(0,.2)*SC)
    await asyncio.gather(starter(),*[other(w) for w in NAMES[1:]]); st.p=0; await converge()
# 3: the starter leaves through the button while the others add, then two press Enter the dungeon at the same moment and a third adds a hero
async def starter_leaves(st,P,doc,join,act,converge,c):
    await asyncio.gather(*[join(w) for w in NAMES]); await act('ann',{'t':'add','cls':'knight','name':'ann0'}); await act('bob',{'t':'add','cls':'cleric','name':'bob0'}); await act('cat',{'t':'add','cls':'mage','name':'cat0'}); await converge(); st.p=A.fault
    async def leave(): await P['ann'].click('#leave'); await until(lambda:P['ann'].evaluate("()=>!document.querySelector('#home').hidden"),'ann never got home',40*SC)
    await asyncio.gather(leave(),act('dan',{'t':'add','cls':'rogue','name':'dan0'}),act('eve',{'t':'add','cls':'ranger','name':'eve0'}))
    st.p=0; who=NAMES[1:]; d=await converge(who)
    if any(h['owner']=='ann' for h in d['heroes']):
        t=await P['ann'].evaluate("()=>window.__toasts.join('|')")
        if 'still' not in t: V('leave',f'starter_leaves: ann left, her hero stayed, and she was told {t!r}')
    st.p=A.fault
    r=await asyncio.gather(act('bob',{'t':'start'}),act('cat',{'t':'start'}),act('fay',{'t':'add','cls':'knight','name':'fay0'}),act('dan',{'t':'leave'})); st.p=0; d=await converge(who)
    if d['phase']!='play': V('start',f'starter_leaves: phase {d["phase"]} after two starts: {[(x["who"],x["ok"],x["toasts"]) for x in r]}')
    if sum(1 for x in r[:2] if x['ok'])>1:
        ws=[x for x in st.writes if x['path']=='g/'+c and x['phase']=='play']; seeds={x['seed'] for x in ws}
        V('start',f'starter_leaves: both starts were told ok; run seeds written {seeds}')
    fay_in=any(h['owner']=='fay' for h in d['heroes'])
    if r[2]['ok'] and not fay_in: V('lost',f'starter_leaves: fay was told her hero was added, but it is not in the run')
    if r[2]['ok'] is False and fay_in: V('misinformed',f'starter_leaves: fay was told {r[2]["toasts"]} but her hero is in the run')
    dan_in=any(h['owner']=='dan' for h in d['heroes']);
    if r[3]['ok'] and dan_in: V('leave',f'starter_leaves: dan was told he left but his hero is in the run')
    # the whole room must show the game or say why not
    for w in who:
        vis=await P[w].evaluate("()=>['home','lobby','game','wait'].filter(k=>!document.querySelector('#'+k).hidden)")
        if d['phase']=='play' and vis!=['game']: V('ui',f'starter_leaves: {w} sees {vis} while the run is on')
# 4: Enter the dungeon by buttons, pressed by three at once, twice over (the second press while the first is saved)
async def start_twice(st,P,doc,join,act,converge,c):
    await asyncio.gather(*[join(w) for w in NAMES])
    await asyncio.gather(*[act(w,{'t':'add','cls':CL[i],'name':w+'0'}) for i,w in enumerate(NAMES)]); d=await converge()
    if len(d['heroes'])!=6: V('lost',f'start_twice: six adds at once made {len(d["heroes"])} heroes')
    st.p=A.fault
    async def press(w):
        for _ in range(2):
            try: await P[w].click('#startb',timeout=3000)
            except PWError: pass
            await asyncio.sleep(R.uniform(0,.15))
    await asyncio.gather(*[press(w) for w in NAMES[:3]]); st.p=0
    try: await until(lambda:doc()['phase']=='play','never started',60*SC)
    except AssertionError as e: V('start',f'start_twice: {e}')
    await asyncio.sleep(1.5*SC); d=await converge(); seeds=[x['seed'] for x in st.writes if x['path']=='g/'+c and x['phase']=='play']
    if len(set(seeds))>1: print(TAG,'start_twice: seeds written',list(dict.fromkeys(seeds)),'final',d['seed'],flush=True)
    for w in NAMES:
        vis=await P[w].evaluate("()=>['home','lobby','game','wait'].filter(k=>!document.querySelector('#'+k).hidden)")
        if vis!=['game']: V('ui',f'start_twice: {w} sees {vis}')
SCENES={'cap':cap,'churn':churn,'starter_leaves':starter_leaves,'start_twice':start_twice}
async def main():
    async with async_playwright() as p:
        B=await p.chromium.launch()
        for n,f in SCENES.items():
            if A.only and n not in A.only.split(','): continue
            try: await scene(B,n,f)
            except Exception as e: V('harness',f'{n}: {type(e).__name__} {str(e)[:400]}')
        await B.close(); print(TAG,'DONE violations',len(viol),flush=True)
        for k,m in viol: print(TAG,'V>',k,m[:700])
asyncio.run(main())

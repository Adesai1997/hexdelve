# Plays online co-op in headless Chromium: separate browser profiles, one shared store that follows the `db` contract 0.2.110. Usage: python3 tests/online.py [case ...]
# The store is a stand-in. It shows that the page copes with what the contract allows, not that the platform behaves this way. SHORTEN=0: renewing a lease never shortens it
import asyncio, contextvars, json, math, os, pathlib, random, re, sys, time
from playwright.async_api import async_playwright, Error as PWError
HERE=pathlib.Path(__file__).resolve().parent; HTML=pathlib.Path(os.environ.get('PAGE',HERE.parent/'index.html')).read_text(encoding='utf-8'); URL='http://hexdelve.test/'
SHORTEN=os.environ.get('SHORTEN','1')=='1'; random.seed(7)
# The page keeps its state to itself, so the copy under test hands out a few names. Nothing else is changed
HOOK="window.T={S:()=>S,floats:()=>floats,busy:()=>!!busy,adrift:()=>adrift(),act,paths,canEnd,validTarget,skillOk,SK,CL,cellsWithin,skRange,live,W,H};\n"
at=HTML.index('// ===== start:'); HTML=HTML[:at]+HOOK+HTML[at:]
class DbError(Exception):
    def __init__(s,code): super().__init__(code); s.code=code

class Store:
    """Documents, leases and listeners. Every reply takes a while, and faults can be set per client"""
    def __init__(s): s.docs={}; s.vers={}; s.leases={}; s.subs=[]; s.faults=[]; s.calls=[]; s.down=set(); s.ro=set(); s.overlap=[]; s.writing={}; s.cache={}; s.log=[]; s.open={}; s.deaf=set()# deaf: clients whose listeners are handed nothing for now, while their calls go through
    def lag(s): return random.uniform(.008,.03)
    # op: acquire, get or set. kind: throw (code), slow (wait, then do it), gate (wait for that event, then do it), hang (never answers), lost (done, but the reply is an error), held (done, but the reply waits till that event), stale (get: an unconfirmed copy)
    def fault(s,who,op,kind,times=1,**k): s.faults.append(dict(who=who,op=op,kind=kind,times=times,**k))
    def take(s,who,op):
        for f in s.faults:
            if f['who']==who and f['op']==op and f['times']>0: f['times']-=1; return f
        return {}
    async def call(s,who,op,path,arg):
        s.calls.append((time.time(),who,op,path)); f=s.take(who,op)
        if op=='set':
            if s.writing.get((who,path)): s.overlap.append((who,path))
            s.writing[who,path]=s.writing.get((who,path),0)+1
        s.open[who]=s.open.get(who,0)+1
        try:
            await asyncio.sleep(s.lag()); t=time.time()
            while who in s.down:
                if time.time()-t>1.2 and op!='get': raise DbError('unavailable')
                await asyncio.sleep(.05)
            if f.get('kind')=='hang': await asyncio.sleep(1e4)
            if f.get('kind')=='throw': raise DbError(f.get('code','unavailable'))
            if f.get('kind')=='slow': await asyncio.sleep(f['wait'])
            if f.get('kind')=='gate': await f['till'].wait()
            out=s.run(who,op,path,arg)
            if f.get('kind')=='lost': raise DbError('unavailable')
            if f.get('kind')=='stale': out['fromCache']=True
            if f.get('kind')=='held': await f['till'].wait()
            await asyncio.sleep(s.lag()); return {'ok':out}
        except DbError as e: return {'code':e.code}
        finally:
            s.open[who]-=1
            if op=='set': s.writing[who,path]-=1
    def run(s,who,op,path,arg):
        if op=='get': return s.snap(path)
        if who in s.ro: raise DbError('invalid_argument')
        if op=='set': s.put(path,arg,who); return None
        assert op=='acquire' and isinstance(arg.get('holder'),str) and arg['holder']; ttl=min(600000,max(1000,arg.get('ttlMs') or 30000))/1000; now=time.time(); l=s.leases.get(path); iso=lambda t:time.strftime('%Y-%m-%dT%H:%M:%S',time.gmtime(t))+'.%03dZ'%(t%1*1000)
        if l and l[1]>now and l[0]!=arg['holder']: return {'acquired':False,'expiresAt':iso(l[1])}
        end=now+ttl
        if l and l[0]==arg['holder'] and not SHORTEN: end=max(end,l[1])
        s.leases[path]=(arg['holder'],end); s.vers[path]=s.vers.get(path,0)+1; s.log.append((who,'lease',s.vers[path])); return {'acquired':True,'version':s.vers[path],'expiresAt':iso(end),'holder':arg['holder']}
    def snap(s,path): return {'id':path.split('/')[-1],'exists':path in s.docs,'data':s.docs.get(path),'fromCache':False}
    def put(s,path,data,who='test'):
        raw=json.dumps(data,ensure_ascii=False,separators=(',',':'))
        if len(raw.encode())>256*1024: raise DbError('invalid_argument')
        if data is None: s.docs.pop(path,None)
        else: s.docs[path]=json.loads(raw); s.log.append((who,'set',data.get('rev'),data.get('f')))
        for x in list(s.subs):
            if x['path']==path or x['path']==path.split('/')[0]: s.send(x)
    def answer(s,x):
        if '/' in x['path']: return s.snap(x['path'])
        q=x['q']; ds=[(k,v) for k,v in sorted(s.docs.items()) if k.startswith(x['path']+'/') and all(v.get(f)==val for f,_,val in q['where'])]
        if q['order']: ds.sort(key=lambda d:d[1].get(q['order'][0]) or 0,reverse=q['order'][1]=='desc')
        return {'docs':[s.snap(k) for k,_ in ds[:q['limit']]]}
    def send(s,x,snap=None,wait=None): x['q_'].put_nowait((time.time()+(s.lag() if wait is None else wait),snap))
    async def pump(s,x):# in order, the newest state at the time of delivery, and silent while the client is offline or deaf. got: what the listener was handed last
        try:
            while True:
                due,snap=await x['q_'].get(); await asyncio.sleep(max(0,due-time.time()))
                while x['who'] in s.down or x['who'] in s.deaf: await asyncio.sleep(.05)
                v=snap or s.answer(x); await x['page'].evaluate("([i,v])=>window.__deliver&&window.__deliver(i,v)",[x['id'],v]); x['got']=v
        except PWError as e:# a page that has gone (closed, reloaded, moved on) is dropped without a word. A listener that throws is caught in the page, so anything else is a fault too
            s.subs=[y for y in s.subs if y is not x]
            if not(x['page'].is_closed() or any(k in str(e) for k in('closed','destroyed','navigat','detached'))): errs.append(f"{x['who']}: a snapshot could not be delivered: {str(e)[:300]}")
    def sub(s,page,who,id,path,q):
        if q: assert path.count('/')%2==0 and len(q['where'])<=10 and all(op=='==' for _,op,_ in q['where']) and 1<=q['limit']<=1000,q
        if sum(x['page']==page for x in s.subs)>=64: return asyncio.ensure_future(page.evaluate("([i,c])=>window.__fail(i,c)",[id,'resource_exhausted']))
        x=dict(page=page,who=who,id=id,path=path,q=q,q_=asyncio.Queue()); s.subs.append(x); c=s.cache.get((who,path))
        if c: s.send(x,dict(c,fromCache=True),0)
        s.send(x); x['task']=asyncio.ensure_future(s.pump(x))
    def unsub(s,page,id):
        for x in list(s.subs):
            if x['page']==page and x['id']==id: s.subs.remove(x); x['task'].cancel()
    async def end(s,who,code):# a listener's one terminal error
        for x in list(s.subs):
            if x['who']==who and '/' in x['path']: s.subs.remove(x); x['task'].cancel(); await x['page'].evaluate("([i,c])=>window.__fail(i,c)",[x['id'],code])
# The page's side of it: frozen snapshots, latency compensation, paths checked when a ref is built, plain JSON bodies
SHIM="""(()=>{window.__said=[];document.addEventListener('DOMContentLoaded',()=>document.querySelectorAll('.net').forEach((e,i)=>i||new MutationObserver(()=>window.__said.push(e.textContent)).observe(e,{childList:true,characterData:true,subtree:true})));
const CFG=__CFG__,jump=+(sessionStorage.jump||0);let skew=jump;const pn=performance.now.bind(performance),dn=Date.now;performance.now=()=>pn()+skew;Date.now=()=>dn()+skew;window.__skip=ms=>{skew+=ms};
// A phone that sleeps: no script runs, timers and performance.now() stand still, Date.now() does not. What came in meanwhile is seen to on waking, answers first. sleepAfter: it falls asleep as the answer to that call arrives
let nap=null,held=[],sleepAfter='';const pnow=performance.now,later=window.setTimeout.bind(window);window.setTimeout=(f,ms,...a)=>later(function go(){if(nap!==null)held.push(()=>later(go,400));else f(...a)},ms);
const awake=()=>nap===null?0:new Promise(ok=>held.unshift(ok));window.__sleep=op=>{sleepAfter=op};window.__asleep=()=>nap!==null;window.__wake=()=>{const gap=pn()-nap;nap=null;skew-=gap;const dw=Date.now;Date.now=()=>dw()+gap;held.splice(0).forEach((f,i)=>later(f,i*5))};
let tabs=1;try{tabs=+(sessionStorage.tab||(sessionStorage.tab=localStorage.tab=+(localStorage.tab||0)+1))}catch(e){}let a=CFG.seed+97*(tabs-1);Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const freeze=o=>{if(o&&typeof o==='object'){Object.values(o).forEach(freeze);Object.freeze(o)}return o},subs=new Map();let n=0;
const snap=(s,pend)=>{const d=freeze(s.data||undefined);return Object.freeze({id:s.id,exists:!!s.exists,data:()=>d,metadata:Object.freeze({fromCache:!!s.fromCache,hasPendingWrites:!!pend})})};
const check=(p,even)=>{if(typeof p!=='string')throw new TypeError('path must be a string');const g=p.split('/');if(!g.every(x=>/^[\\w\\-.~:@+]{1,200}$/.test(x)&&x!=='.'&&x!=='..')||(g.length%2===0)!==even)throw new TypeError('bad path '+p);return p};
const plain=(o,d)=>{if(d>32)return false;if(o===null||typeof o==='string'||typeof o==='boolean')return true;if(typeof o==='number')return Number.isFinite(o);if(typeof o!=='object')return false;const p=Object.getPrototypeOf(o);return(Array.isArray(o)||p===Object.prototype)&&Object.values(o).every(x=>plain(x,d+1))};
const call=async(op,p,x)=>{const r=await window.__call(op,p,x===undefined?null:x);if(op===sleepAfter){sleepAfter='';nap=pn()}await awake();if(r.code)throw Object.freeze({code:r.code,message:'mock'});return r.ok};
window.__deliver=(i,v)=>{if(nap!==null){held.push(()=>window.__deliver(i,v));return}const s=subs.get(i);if(!s)return;if(v.docs){const docs=v.docs.map(d=>snap(d));s.next(Object.freeze({docs:Object.freeze(docs),size:docs.length,empty:!docs.length,docChanges:()=>[],metadata:{fromCache:!!v.fromCache,hasPendingWrites:false}}));return}s.last=v;s.next(snap(v))};
window.__fail=(i,c)=>{const s=subs.get(i);subs.delete(i);if(s)s.error?s.error({code:c,message:'mock'}):window.__bad('listener died without a handler')};
const safe=f=>v=>{try{f(v)}catch(e){window.__bad('a listener threw: '+String(e&&(e.stack||e.code||e)).slice(0,400))}};// the page's listener must never throw. Without this the store would only lose a listener
const listen=(p,q,next,error)=>{const i=++n;subs.set(i,{p,next:safe(next),error});window.__sub(i,p,q);return()=>{if(subs.delete(i))window.__unsub(i)}};
const same=p=>[...subs.values()].filter(s=>s.p===p);
const doc=p=>{check(p,true);return Object.freeze({id:p.split('/').pop(),path:p,get:async()=>snap(await call('get',p)),
  set:async d=>{if(!d||Array.isArray(d)||!plain(d,1)||new Blob([JSON.stringify(d)]).size>262144){window.__bad('a body that is not plain JSON, or too big');throw{code:'invalid_argument',message:'mock'}}const body=JSON.parse(JSON.stringify(d)),own=same(p);await null;own.forEach(s=>s.next(snap({id:p.split('/').pop(),exists:true,data:body},true)));
    try{await call('set',p,body)}catch(e){same(p).forEach(s=>s.last&&s.next(snap(s.last)));throw e}},
  acquire:async o=>call('acquire',p,o),onSnapshot:(f,e)=>listen(p,null,f,e)})};
const query=(p,q)=>Object.freeze({where:(f,o,v)=>query(p,{...q,where:[...q.where,[f,o,v]]}),orderBy:(f,d)=>query(p,{...q,order:[f,d||'asc']}),limit:l=>query(p,{...q,limit:l}),onSnapshot:(f,e)=>listen(p,q,f,e)});
const db=Object.freeze({doc,collection:p=>query(check(p,false),{where:[],order:null,limit:1000})});
const user=Object.freeze({id:async()=>CFG.id,can:async()=>CFG.can,isOwner:async()=>false,canEdit:async()=>false});
const got={};window.claude=Object.freeze({use:k=>got[k]||(got[k]=new Promise(ok=>{if(CFG.use==='never')return;setTimeout(()=>ok(CFG.use==='null'?null:k==='db'?db:k==='user'?user:null),CFG.late||5)}))})})()"""

# Every case has a store of its own. Cases run side by side, so it hangs on the task
NOW=contextvars.ContextVar('store'); errs=[]; B=None; stores=[]
class Mine:
    def __getattr__(s,k): return getattr(NOW.get(),k)
    def __setattr__(s,k,v): setattr(NOW.get(),k,v)
st=Mine()
def moves(st,pg): pg.on('request',lambda r:[st.unsub(pg,x['id']) for x in list(st.subs) if x['page']==pg] if r.is_navigation_request() else None)# a page that loads anew has no listeners left. A new #hash is no such thing
async def second(pg,who):# one more tab in the same browser, so the same player
    p=await pg.context.new_page(); p.who=who; p.set_default_timeout(15000); p.on('pageerror',lambda e:errs.append(f'{who}: {e}')); return p
async def anew(pg): p=await second(pg,pg.who); await pg.close(); await p.set_viewport_size(pg.viewport_size); return p# the page closed, and later opened again
async def browser_page(who,size=(1280,860),can=True,**cfg):
    st=NOW.get(); ctx=await B.new_context(viewport={'width':size[0],'height':size[1]},has_touch=size[0]<500,is_mobile=size[0]<500); pg=await ctx.new_page(); pg.who=who; pg.set_default_timeout(15000)
    pg.on('pageerror',lambda e:errs.append(f'{who}: {e}')); pg.on('console',lambda m:errs.append(f'{who}: console {m.text}') if m.type=='error' and 'Failed to load resource' not in m.text else None)
    await ctx.route('**/*',lambda r:r.fulfill(body=HTML,content_type='text/html') if r.request.url.startswith(URL) else r.abort())
    bind=ctx.expose_binding; await bind('__call',lambda s,op,p,x:st.call(s['page'].who,op,p,x)); await bind('__sub',lambda s,i,p,q:st.sub(s['page'],s['page'].who,i,p,q) and None); await bind('__unsub',lambda s,i:st.unsub(s['page'],i)); await bind('__bad',lambda s,x:errs.append(f'{who}: {x}'))
    ctx.on('page',lambda p:moves(st,p)); moves(st,pg)
    await ctx.add_init_script(SHIM.replace('__CFG__',json.dumps(dict(id=who,can=can,seed=sum(map(ord,who))*7919,**cfg)))); return pg
async def S(pg): return await pg.evaluate("()=>T.S()")
def D(c): return st.docs.get('g/'+c)
def view(s): return {k:v for k,v in s.items()}
async def until(f,what,t=15):# t is patience for a busy machine. What has to be quick is measured apart
    e=time.time()+t
    while True:
        v=f(); v=await v if asyncio.iscoroutine(v) else v
        if v: return v
        assert time.time()<e,'timed out: '+(what() if callable(what) else what); await asyncio.sleep(.03)
# Every page shows exactly what the store holds, nobody is still saving, and no action was counted twice
async def converged(c,*pgs,t=15):
    async def ok(): return all([(await pg.evaluate("()=>!T.busy()&&JSON.stringify(T.S())")) and view(await S(pg))==view(D(c)) for pg in pgs])
    await until(ok,lambda:f'{c} did not converge, store rev {D(c)["rev"]} f {D(c)["f"]}, log {st.log[-12:]}',t); await asyncio.sleep(.15); assert await ok()
    d=D(c); assert len(set(d['did']))==len(d['did']),'an action was applied twice'; return d
async def cell(pg,x,y):
    await pg.evaluate("""([x,y])=>{const c=document.querySelector('#cv'),r=c.getBoundingClientRect(),q=Math.sqrt(3),s=r.width/(1.8+q*26.5);c.dispatchEvent(new MouseEvent('click',{clientX:r.left+.9*s+s*q*(x+.5*(y&1))+s*q/2,clientY:r.top+.9*s+s+1.5*s*y,bubbles:true}))}""",[x,y])
async def net(pg): return await pg.evaluate("()=>{const e=[...document.querySelectorAll('.net')].find(e=>e.offsetParent||e.getClientRects().length);return e?e.textContent:''}")
async def sees(pg,text,t=15): await until(lambda:_has(pg,text),lambda:f'{pg.who} never said {text!r}',t)
async def _has(pg,text): return await pg.evaluate("t=>{const i=window.__said.findIndex(x=>x.includes(t));if(i>=0)window.__said.splice(0,i+1);return i>=0}",text)
async def toast(pg,text): await until(lambda:pg.evaluate("t=>{const e=document.querySelector('#toast');return !e.hidden&&e.textContent.includes(t)}",text),f'no toast {text!r}')
async def node(js):# without holding up the store, which answers from this same process
    p=await asyncio.create_subprocess_exec('node','-e',"const L=require('./logic.js'),{W,H,I}=L;"+js,cwd=HERE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE); out,err=await p.communicate(); assert p.returncode==0,err.decode()[-600:]; return json.loads(out)
# A fight in the first room of a fixed map. heroes: class, name, owner. One goblin that can take a lot, next to the first hero
async def fight(c,heroes,rev=10):
    return await node("""const S=L.newState(%s,'x');for(const [c,n,o] of %s)L.apply(S,o,{t:'add',cls:c,name:n});L.apply(S,'x0',{t:'x'});L.apply(S,S.heroes[0].owner,{t:'start'});S.seed=S.lseed=S.useed=77;S.tf='77:1';S.traps=[];S.vault=S.haven=-1;S.log=[];S.fx=[];S.rev=%d;S.at=Date.now();
      const cs=L.mapOf(S).rooms[0].cells,a=cs[0],n=cs.filter(([x,y])=>L.hd(x,y,...a)===1),free=[a,...n.slice(1),...cs.filter(([x,y])=>L.hd(x,y,...a)>1)];S.loot=[];S.seen='1'.repeat(W*H);S.mode='combat';S.round=1;S.ready={};S.heroes.forEach((h,i)=>{h.ap=2;h.mp=h.mv;h.cd={};[h.x,h.y]=free[i]});
      S.foes=[{id:'f',kind:'goblin',x:n[0][0],y:n[0][1],hp:90,mhp:90,dmg:1,arm:0,awake:true,g:1,st:{}}];console.log(JSON.stringify(S))"""%(json.dumps(c),json.dumps(heroes),rev))
async def join(c,*pgs):
    for pg in pgs: await pg.evaluate("h=>{location.hash=h}",'party-'+c) if pg.url.startswith(URL) else await pg.goto(URL+'#party-'+c)
    for pg in pgs: await until(lambda:pg.evaluate("c=>!!T.S()&&T.S().code===c&&!T.S().solo",c),f'{pg.who} could not open {c}')
TWO=[['knight','Brann','ann'],['cleric','Tove','bob']]
async def party(c,*pgs,heroes=TWO,edit=None):
    s=await fight(c,heroes)
    if edit: edit(s)
    st.put('g/'+c,s); await join(c,*pgs); return s
# One step that is always legal for that player's hero: the first hex they can reach. Returns what to click
async def stepcell(pg,i): return await pg.evaluate("i=>{const s=T.S(),h=s.heroes[i],P=T.paths(s,h),k=P.d.findIndex((d,k)=>d===1&&T.canEnd(s,k%T.W,k/T.W|0,h));return k<0?null:[k%T.W,k/T.W|0]}",i)
async def strike(pg): await pg.click('[data-fk=skstrike]'); f=(await S(pg))['foes'][0]; await cell(pg,f['x'],f['y'])
async def idle(pg): await until(lambda:pg.evaluate("()=>!T.busy()"),f'{pg.who} is stuck saving',20)

# ---------------- the whole evening, through the buttons
async def flow():
    a=await browser_page('ann'); b=await browser_page('bob',(375,780)); await a.goto(URL); await b.goto(URL)
    await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online'); await a.click('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); c=(await a.text_content('#lcode')).lower()
    await until(lambda:b.evaluate("c=>document.querySelector('#open').textContent.includes(c)",c.upper()),'the open party is not listed'); await b.fill('#joinc',c); await b.tap('#joinf button'); await b.wait_for_selector('#lobby:not([hidden])')
    await a.click('.cls[data-k=knight]'); await a.fill('#hname','Brann'); await b.tap('.cls[data-k=cleric]'); await b.fill('#hname','Tove'); await asyncio.gather(a.click('#addb'),b.tap('#addb')); await until(lambda:len(D(c)['heroes'])==2,'both heroes must join'); await converged(c,a,b)
    assert await a.input_value('#hname')=='' and {h['owner'] for h in D(c)['heroes']}=={'ann','bob'}; await b.click('#startb'); await until(lambda:D(c)['phase']=='play','never started'); await converged(c,a,b); assert await a.locator('#game').is_visible()
    ix={h['owner']:i for i,h in enumerate(D(c)['heroes'])}; A,Bo=ix['ann'],ix['bob']
    # both walk at once
    if D(c)['mode']=='explore': await asyncio.gather(*[cell(p,*await stepcell(p,i)) for p,i in((a,A),(b,Bo))]); await asyncio.gather(idle(a),idle(b)); await converged(c,a,b)
    # on to a chest next to the knight: found by one, in the bag for both
    async def stage(js): s=await node("const S=%s,m=L.mapOf(S),A=%d,B=%d,near=(x,y)=>L.cellsWithin(x,y,1).filter(([a,b])=>m.t[I(a,b)]&&L.hd(a,b,x,y)===1),put=(u,[x,y])=>{u.x=x;u.y=y};S.rev++;S.fx=[];%s;console.log(JSON.stringify(S))"%(json.dumps(D(c)),A,Bo,js)); st.put('g/'+c,s); return s
    s=await stage("S.foes=[];S.mode='explore';const r=m.rooms[0];S.loot=S.loot.filter(l=>l.k==='stairs');S.loot.push({k:'chest',x:r.x,y:r.y});S.heroes[A].eq.weapon=L.genItem(L.rng(3),1,{id:'w0',slot:'weapon',cls:'knight',min:1});S.heroes[A].eq.armor=L.genItem(L.rng(3),1,{id:'w1',slot:'armor'});S.heroes[A].eq.trinket=L.genItem(L.rng(3),1,{id:'w2',slot:'trinket'});const n=near(r.x,r.y);put(S.heroes[A],n[0]);put(S.heroes[B],n[2]);S.seen='1'.repeat(W*H)")
    await converged(c,a,b); l=s['loot'][-1]; await cell(a,l['x'],l['y']); await a.wait_for_selector('#find:not([hidden])'); d=await converged(c,a,b); assert len(d['bag'])==1 and await b.locator('#find').is_hidden() and 'Bag · 1' in await b.text_content('#bagt'); await a.click('#find [data-fk=close]')
    await stage("S.bag.push(L.genItem(L.rng(5),1,{id:'z0',slot:'armor'}))"); await converged(c,a,b); await a.click('#bag [data-fk=eqz0]'); await until(lambda:D(c)['heroes'][A]['eq']['armor']['id']=='z0','equip'); await converged(c,a,b); assert 'Bag · 2' in await b.text_content('#bagt')
    # a fight: both act, both end their turn, and the dungeon answers once
    await stage("const r=m.rooms[0],n=near(r.x,r.y);put(S.heroes[A],[r.x,r.y]);put(S.heroes[B],n[1]);S.mode='combat';S.round=1;S.ready={};S.heroes.forEach(h=>{h.ap=2;h.mp=h.mv;h.cd={}});S.foes=[{id:'f',kind:'goblin',x:n[0][0],y:n[0][1],hp:40,mhp:40,dmg:1,arm:0,awake:true,g:1,st:{}}]"); await converged(c,a,b)
    await strike(a); await until(lambda:D(c)['foes'][0]['hp']<40,'strike'); await b.tap('[data-fk=sksmite]'); f=D(c)['foes'][0]; await cell(b,f['x'],f['y']); await idle(b); d=await converged(c,a,b); assert d['heroes'][A]['ap']==1 and d['heroes'][Bo]['ap']==1
    async def endturn(p): await p.click('[data-fk=end]'); await p.wait_for_timeout(450); await p.click('[data-fk=endyes]')
    await endturn(a); await until(lambda:D(c)['ready'].get('ann'),'ann is done'); await converged(c,a,b); t=await a.text_content('#turnbox'); assert 'Waiting for 1 more player to end their turn' in t and 'Tove' in t and 'Brann' not in t,t; assert '1 more player still to end' not in await b.text_content('#turnbox')
    await a.screenshot(path='/tmp/hexdelve-o1_waiting_desktop.png'); await b.screenshot(path='/tmp/hexdelve-o1_partner_mobile.png',full_page=True); await endturn(b); await until(lambda:D(c)['round']==2,'round 2'); await converged(c,a,b)
    # the stairs, pressed by both at the same moment: one floor down, not two
    await stage("S.foes=[];S.mode='explore';const s=S.loot.find(l=>l.k==='stairs');S.seen='1'.repeat(W*H);put(S.heroes[A],[s.x,s.y]);put(S.heroes[B],near(s.x,s.y)[0])"); await converged(c,a,b); await a.click('#actions .btn'); await until(lambda:D(c)['floor']==2,'floor 2'); d=await converged(c,a,b); assert all(h['lvl']==2 for h in d['heroes']) and await b.text_content('#gfloor')=='Floor 2 of 3'
    # the Warden at his last breath, then back to the party room, pressed by both
    await stage("S.floor=3;L.populate(S);const M=L.mapOf(S),w=S.foes.find(f=>f.kind==='warden');S.foes=[w];w.hp=1;w.awake=true;S.mode='combat';S.round=1;S.ready={};S.seen='1'.repeat(W*H);const n=L.cellsWithin(w.x,w.y,1).filter(([a,b])=>M.t[I(a,b)]&&L.hd(a,b,w.x,w.y)===1);S.heroes.forEach((h,i)=>{h.ap=2;h.mp=h.mv;put(h,n[i])})"); await converged(c,a,b)
    await strike(a); await until(lambda:D(c)['phase']=='won','the Warden must fall'); await converged(c,a,b); assert await a.text_content('#ovt')=='Victory' and await b.text_content('#ovt')=='Victory'
    async def back(press,p):# the one who is second may find the button gone already
        try: await press('#ovb',timeout=3000)
        except PWError: assert await p.locator('#lobby').is_visible()
    await asyncio.gather(back(a.click,a),back(b.tap,b)); await asyncio.gather(idle(a),idle(b)); d=await converged(c,a,b); assert d['phase']=='lobby' and len(d['heroes'])==2 and await b.locator('#lobby').is_visible()
    for p in(a,b): assert 'moved on' not in await p.evaluate("()=>{const t=document.querySelector('#toast');return t.hidden?'':t.textContent}"),'the second press finds the party room, and that is all'
    await a.click('#startb'); await until(lambda:D(c)['phase']=='play','second run'); await converged(c,a,b); await a.context.close(); await b.context.close()

# ---------------- two at once
async def together():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('twoat',a,b); r0=D('twoat')['rev']
    for n in range(3):
        ps=[await stepcell(a,0),await stepcell(b,1)]; do=[(p,x) for p,x in zip((a,b),ps) if x]; await asyncio.gather(*[cell(p,*x) for p,x in do]); await asyncio.gather(idle(a),idle(b)); d=await converged('twoat',a,b)
        for (p,x) in do:
            h=d['heroes'][0 if p is a else 1]; assert [h['x'],h['y']]==x or ps[0]==ps[1],'a move got lost'
    r=D('twoat')['rev']; assert r-r0>=5
    # clicks while one is being saved are refused, and the page says so. They are not kept for later
    box=lambda:a.evaluate("()=>['.side','.hint','#cv'].map(q=>{const r=document.querySelector(q).getBoundingClientRect();return[r.top,r.left,r.width,r.height]})"); still=await box(); st.fault('ann','set','slow',wait=1.6)
    f=D('twoat')['foes'][0]; hp=f['hp']; await a.evaluate("()=>0"); s=D('twoat'); s['heroes'][0].update(ap=2,x=s['heroes'][0]['x']); s=await node("const S=%s,f=S.foes[0],m=L.mapOf(S),h=S.heroes[0];const n=L.cellsWithin(h.x,h.y,1).filter(([x,y])=>m.t[I(x,y)]&&!L.occupied(S,x,y))[0];f.x=n[0];f.y=n[1];h.mp=3;S.rev++;S.fx=[];console.log(JSON.stringify(S))"%json.dumps(s)); st.put('g/twoat',s); await converged('twoat',a,b)
    await strike(a); await sees(a,'Saving your move'); assert await box()==still,'the note must not move anything'; await a.screenshot(path='/tmp/hexdelve-o2_saving.png')
    for _ in range(3): await cell(a,*(await stepcell(a,0)))
    await sees(a,'That click was not used'); await idle(a); d=await converged('twoat',a,b); assert d['rev']==s['rev']+1 and d['foes'][0]['hp']<hp and d['heroes'][0]['mp']==3 and await net(a)=='','three refused clicks must not turn into moves'
    # an End turn that arrives after the round has moved on does nothing
    s=D('twoat'); await a.evaluate("r=>T.act({t:'end',r})",s['round']-1); assert (await converged('twoat',a,b))['rev']==s['rev']
    rate=max(sum(1 for t,w,*_ in st.calls if w=='ann' and t0<=t<t0+1) for t0,w,*_ in st.calls if w=='ann'); assert rate<=30,f'{rate} calls in a second'
    await a.context.close(); await b.context.close()

# ---------------- leases
async def leases():
    a,b,g=[await browser_page(w) for w in('ann','bob','gus')]; await party('lease',a,b)
    # somebody vanished while holding the lease
    st.leases['lk/lease']=('ghost',time.time()+2.2); t=time.time(); await strike(a); await sees(a,'Waiting for another player’s move'); await until(lambda:D('lease')['foes'][0]['hp']==83,'the move must go through once the lease is over',5); assert 1.5<time.time()-t<4; await converged('lease',a,b)
    # the next player does not wait out a lease that is done with
    t=time.time(); await b.evaluate("()=>0"); await cell(b,*(await stepcell(b,1))); await idle(b); await converged('lease',a,b); took=time.time()-t
    if SHORTEN: assert took<2.5,f'handover took {took:.1f} s'
    # a page closed halfway: it had the lease and was reading, so nothing was written and the others only wait
    await party('halfw',a,b); st.fault('ann','get','hang'); await strike(a); await asyncio.sleep(.2); await a.context.close(); r=D('halfw')['rev']; await cell(b,*(await stepcell(b,1))); await idle(b); d=await converged('halfw',b); assert d['rev']==r+1 and d['foes'][0]['hp']==90
    # closed after the write was sent: it lands, once, and the page finds it there on its return
    a=await browser_page('ann'); await join('halfw',a); st.fault('ann','set','slow',wait=.6); await strike(a); await until(lambda:st.writing.get(('ann','g/halfw')),'the write is sent'); await asyncio.sleep(.05); await a.reload(); await until(lambda:D('halfw')['foes'][0]['hp']==83,lambda:f'the write that was on its way {st.log[-6:]}'); await converged('halfw',a,b)
    for p in(a,b,g): await p.context.close()
async def apart(f,*k,**o): NOW.set(Store()); stores.append(NOW.get()); await f(*k,**o)# with a store of its own, as a task
said=lambda p:p.evaluate("()=>window.__said.join('|')")
# One player who acts every 0.8 seconds leaves no gap between leases. The others get their turn all the same, and those who have not acted for two minutes hold nobody up more than now and then, and still find a gap when they come back
async def turns():
    WALK="i=>{const s=T.S(),h=s.heroes[i],P=T.paths(s,h),k=P.d.map((d,k)=>d===1&&T.canEnd(s,k%T.W,k/T.W|0,h)?k:-1).filter(k=>k>=0),q=k[Math.random()*k.length|0];return k.length?T.act({t:'move',h:h.id,x:q%T.W,y:q/T.W|0}):false}"; LET='Giving the others a turn'
    async def case(c,who,most=None,did='zz',ago=False,**edit):# most: how long the others may wait, or None if they do nothing. did: the last action before this
        if most and not SHORTEN: most*=2
        P=[await browser_page(w) for w in['ann']+who]; await party(c,*P,heroes=(TWO+[['mage','Ilsa','cat']])[:len(P)],edit=lambda s:(s.update(did=[did] if did else [],**edit),s['foes'][0].update(hp=999,mhp=999),[h.update(ap=99,mp=99) for h in s['heroes']])); on=True; n=0
        async def busy():
            nonlocal n
            while on: t=time.time(); n+=bool(await P[0].evaluate(WALK,0)); await asyncio.sleep(max(.02,.8-time.time()+t))
        async def other(i):
            for _ in range(2 if len(P)<3 else 1):
                t=time.time()
                while not await P[i].evaluate(WALK,i): assert time.time()-t<most,f'{c}: {P[i].who} got no turn'# a hex that somebody else has just taken
                assert time.time()-t<most,f'{c}: {P[i].who} waited {time.time()-t:.1f} s for a turn'; await asyncio.sleep(.3)
        a=asyncio.ensure_future(busy()); await asyncio.sleep(1.5 if most else .5)
        if not most: await P[0].evaluate("m=>window.__skip(m)",130000 if ago else 0); await asyncio.sleep(5)
        try: await asyncio.gather(*[other(i) for i in range(1,len(P)) if most])
        finally: on=False; await a
        x=await said(P[0])
        if most: assert LET in x and 'Waiting for another player’s move' in await said(P[1]),x
        else: assert LET not in x and n>5,f'{n} saves, {x}'
        await converged(c,*P)
        for p in P: await p.context.close()
    await asyncio.gather(apart(case,'turn2',['bob'],7),apart(case,'turn3',['bob','cat'],12)); await asyncio.gather(apart(case,'turn7',['bob'],13,did=''),apart(case,'turn8',['bob'],13,away={'bob':True},did='')); await asyncio.gather(apart(case,'turn4',['bob'],did=''),apart(case,'turn5',['bob'],ago=True),apart(case,'turn6',['bob'],away={'bob':True}))
    # nobody is held up for a player who has ended their turn, for their own last action before a reload, or on the way out. A reload starts the page's random numbers over, so some are used up, or it would give out the same action ids again
    a,b=await browser_page('ann'),await browser_page('bob'); await party('turn9',a,b,edit=lambda s:(s['foes'][0].update(hp=999,mhp=999),[h.update(ap=99,mp=99) for h in s['heroes']])); fast=lambda k:a.evaluate("async([w,k])=>{const f=eval(w);let n=0;while(n<k)n+=!!await f(0)}",[WALK,k])
    await fast(1); assert await b.evaluate(WALK,1); await b.evaluate("()=>T.act({t:'end',r:T.S().round})"); assert D('turn9')['ready']; await converged('turn9',a,b); await fast(10); assert LET not in await said(a),'he can do nothing'
    await b.context.close(); st.put('g/turn9',dict(D('turn9'),ready={},rev=D('turn9')['rev']+1)); await fast(1); await a.reload(); await until(lambda:a.evaluate('()=>!!T.S()'),'open'); await a.evaluate('()=>{for(let i=0;i<999;i++)Math.random()}'); await fast(6); assert LET not in await said(a),'it was her own action'
    await room('turna',[['knight','A1','ann'],['rogue','B1','bob']],a); add="T.act({t:'add',cls:'mage',name:''})"; await a.evaluate('()=>'+add); s=D('turna'); st.put('g/turna',dict(s,did=s['did']+['zz'],rev=s['rev']+1)); await a.evaluate("async()=>{for(let i=0;i<3;i++)await %s;window.__said=[]}"%add); await a.click('#leave'); await home(a); assert LET not in await said(a) and names('turna')==['B1']; await a.context.close()
# The store answers, but somebody else has the lease: that is no outage. One that begins meanwhile is
async def blame():
    async def case(c,skip,text):
        a=await browser_page('ann'); await party(c,a); st.leases['lk/'+c]=('ghost',time.time()+60); await strike(a); await sees(a,'Waiting for'); st.fault('ann','acquire','hang',times=99); await a.evaluate("m=>window.__skip(m)",skip); await toast_after(a,text,12); await idle(a); assert D(c)['rev']==10; await a.context.close()
    async def own():# the renewal of this page's own lease is slow, so the page is in its own way and no other player is to blame
        a=await browser_page('ann'); await party('blam3',a); st.fault('ann','get','slow',wait=.3); await strike(a); await until(lambda:'lk/blam3' in st.leases,'the lease'); st.fault('ann','acquire','slow',wait=3.6); await idle(a); await a.evaluate("()=>{window.__said=[]}"); await strike(a); await sees(a,'Waiting for the last save to finish'); await idle(a); assert 'another' not in await said(a); assert (await converged('blam3',a))['foes'][0]['hp']==76; await a.context.close()
    await asyncio.gather(apart(case,'blam1',13200,'Other players kept the party busy'),apart(case,'blam2',9500,'Could not reach the party'),apart(own))
# An older write on top of a newer state is put back. The numbers that float up over the map have been seen by then
async def seenfx():
    P=[await browser_page(w) for w in('ann','bob','gus')]; a=P[0]; await party('fxtwo',*P); old=json.loads(json.dumps(D('fxtwo'))); num=lambda:asyncio.gather(*[p.evaluate("()=>[...F].map(f=>f.s)") for p in P])
    for p in P: await p.evaluate("()=>{window.F=new Set();setInterval(()=>T.floats().forEach(f=>F.add(f)),10)}")
    await strike(a); await converged('fxtwo',*P); new=json.loads(json.dumps(D('fxtwo'))); assert await num()==[['-7']]*3
    st.put('g/fxtwo',dict(old,rev=old['rev']+1,f=0)); await until(lambda:D('fxtwo')['foes'][0]['hp']==83,'put back'); await converged('fxtwo',*P); assert await num()==[['-7']]*3,f'shown twice: {await num()}'
    # an old copy out of order, while the store holds the newest: nothing to write and nothing to show
    await strike(a); await converged('fxtwo',*P); r=D('fxtwo')['rev']; x=next(x for x in st.subs if x['page']==a and x['path']=='g/fxtwo'); st.send(x,dict(id='fxtwo',exists=True,data=new,fromCache=False),0); await asyncio.sleep(1.8); await converged('fxtwo',*P); assert D('fxtwo')['rev']==r and await num()==[['-7']*2]*3,f'shown twice: {await num()}'
    for p in P: await p.context.close()
# A write that takes longer than its lease and lands on top of another player's move
async def late(close):
    c='lateb' if close else 'latea'; a,b,g=[await browser_page(w) for w in('ann','bob','gus')]; await party(c,a,b,g); st.fault('ann','set','slow',wait=5.2); await strike(a); await asyncio.sleep(.4)
    x=await stepcell(b,1); await cell(b,*x); await sees(b,'Waiting for another player’s move')
    if close: await a.context.close()
    await until(lambda:D(c)['heroes'][1]['x']==x[0] and D(c)['heroes'][1]['y']==x[1],'bob moves once the lease is over',12); await until(lambda:[s for s in st.log[-40:] if s[0]=='ann' and s[1]=='set'] and D(c)['foes'][0]['hp']==83,'the late write lands',12) if not close else await asyncio.sleep(1.6)
    await asyncio.sleep(1.8); d=await converged(c,*([b,g] if close else [a,b,g])); h=d['heroes'][1]; assert [h['x'],h['y']]==x,'bob’s move was overwritten by an older write'
    if not close: assert d['foes'][0]['hp']==83 and d['heroes'][0]['ap']==1,'ann’s own move must survive too, once'
    for p in(b,g)+(() if close else (a,)): await p.context.close()
# Two older writes. The second lands on top of the state that was just put back, and the page hears of it while the answer to its own write is still on its way: that one is put back as well.
# Nobody else has the page open, so nobody else would, and a reload would lose the move. Then the same with a put-back that fails: the next one does it
async def late2():
    c='late2'; a=await browser_page('ann'); await party(c,a); sub=next(x for x in st.subs if x['page']==a and x['path']=='g/'+c); old=json.loads(json.dumps(D(c)))
    shown=lambda:sub.get('got',{}).get('data') is D(c); sets=lambda n:[x[2] for x in st.log[n:] if x[:2]==('ann','set')]# shown: the page has been handed what the store holds now
    async def lands(): st.put('g/'+c,dict(old,rev=old['rev']+1,f=0)); await until(shown,'the late write is not shown')
    async def mended(n,k,r):# back in the store, the page shows it, and nothing more is written
        await until(lambda:D(c)['foes'][0]['hp']==83,lambda:f'the move is gone from the store and stays gone: {st.log[n:]}',15); await asyncio.sleep(1.6); d=await converged(c,a); assert d['foes'][0]['hp']==83 and d['rev']==r and len(sets(n))==k,f'{k} writes to put it back, not {sets(n)}'
    await strike(a); await idle(a); new=await converged(c,a); assert new['foes'][0]['hp']==83 and new['f']>0
    n=len(st.log); go=asyncio.Event(); st.fault('ann','set','held',till=go); await lands(); await until(lambda:D(c)['f']>new['f'] and shown(),'the first late write is not put back'); await lands(); go.set(); await mended(n,2,new['rev']+2)
    await until(lambda:not st.open.get('ann'),'calls still open'); n=len(st.log); go=asyncio.Event(); st.fault('ann','acquire','held',till=go); st.fault('ann','set','throw',code='quota_exceeded')
    await lands(); await until(lambda:a.evaluate("()=>T.busy()"),'no put-back'); await lands(); go.set(); await mended(n,1,new['rev']+3); assert not st.faults[-1]['times'],'the write that fails was never tried'
    await a.context.close()
# A late write that the page hears of while its own newer write still waits for its answer. Until that answer the page shows the state before its action, so the older copy looks like news to it.
# ann's first write stalls, bob moves in the gap and closes his page, her second try lands on top of his move and the first write on top of that. Her listener was silent meanwhile (again: it had ended, and the page listens anew)
# and hands her the store's copy before the answer comes. Nobody else is there to put bob's move back, and a reload would lose it
async def late3(again):
    c='late4' if again else 'late3'; a,b=[await browser_page(w) for w in('ann','bob')]; await party(c,a,b); p='g/'+c; g1,g2=asyncio.Event(),asyncio.Event(); st.fault('ann','set','gate',till=g1); st.fault('ann','set','held',till=g2); n=len(st.log)
    sets=lambda w:[x for x in st.log[n:] if x[:2]==(w,'set')]; sub=lambda:next((s for s in st.subs if s['page']==a and s['path']==p),None); spot=lambda s:[s['heroes'][1]['x'],s['heroes'][1]['y']]
    await strike(a); await until(lambda:st.writing.get(('ann',p)),'ann’s write is not on its way'); st.deaf.add('ann')
    if again: await st.end('ann','unavailable')
    x=await stepcell(b,1); await cell(b,*x); await until(lambda:sets('bob'),'bob moves once ann’s lease is over',12); await idle(b); await b.context.close()
    await until(lambda:sets('ann'),'ann’s second try',15); new=json.loads(json.dumps(D(c))); assert new['foes'][0]['hp']==83 and spot(new)==x,'the second try is made on top of bob’s move'
    g1.set(); await until(lambda:len(sets('ann'))>1,'the late write lands'); assert D(c)['f']<new['f'] and spot(D(c))!=x
    st.deaf.discard('ann'); await until(lambda:sub() and sub().get('got',{}).get('data') is D(c) and sub()['q_'].empty(),'the listener hands over the late write',8); await asyncio.sleep(.2); g2.set(); await idle(a)
    await until(lambda:D(c)['rev']>new['rev'],lambda:f'bob’s move is gone from the store and stays gone: {st.log[n:]}',6); d=await converged(c,a); assert spot(d)==x and d['foes'][0]['hp']==83 and d['heroes'][0]['ap']==1 and d['rev']==new['rev']+1,'both moves, once each'
    await asyncio.sleep(1.6); assert len(sets('ann'))==3 and D(c) is d,f'one write to put it back: {st.log[n:]}'; assert st.overlap==[('ann',p)],'the second try, while the first had no answer'; st.overlap.clear(); await a.context.close()
# The same two writes of one save, and nothing that tells the page: her listener stays silent, and the second try gets an error for an answer though it is in the store (lost), no answer at all (mute), or its answer after the lease is over (slow).
# So the page goes round once more and finds its action in the store. But that is the first write, landed late, and bob's move is not in it. The page knows what it sent after that, and sends that again just as it was.
# mute: the second try and its copy look the same, so the store holding one does not show that the other has landed. It counts as on its way until its answer comes
# mate: cat has moved on top of the second try before the first write lands. What ann sends again keeps its numbers, so cat's page, which has seen more than that, puts its own state back and no move is lost
async def late5(kind):
    heard=kind=='mate2'; kind='mate' if heard else kind; c=dict(lost='late5',mute='late6',slow='late7',mate='late9' if heard else 'late8')[kind]; P=[await browser_page(w) for w in('ann','bob','cat')[:3 if kind=='mate' else 2]]; a,b,k=P[0],P[1],P[-1]; here=[a,k] if kind=='mate' else [a]; await party(c,*P,heroes=(TWO+[['mage','Ilsa','cat']])[:len(P)]); p='g/'+c
    g1,g2,g3=[asyncio.Event() for _ in range(3)]; st.fault('ann','set','gate',till=g1); st.fault('ann','set','lost') if kind=='lost' else st.fault('ann','set','held',till=g2); n=len(st.log); errors=kind in('lost','mute')
    sets=lambda w:[x for x in st.log[n:] if x[:2]==(w,'set')]; spot=lambda s,i=1:[s['heroes'][i]['x'],s['heroes'][i]['y']]; over=lambda:st.leases.pop('lk/'+c,None); copy=lambda:json.loads(json.dumps(D(c))); adrift=lambda:a.evaluate("()=>!!T.adrift()")
    await strike(a); await until(lambda:st.writing.get(('ann',p)),'ann’s write is not on its way'); st.deaf.add('ann')
    if kind=='mute': await a.evaluate("()=>{const t=setTimeout;window.setTimeout=(f,ms,...k)=>t(f,ms===6000?700:ms,...k)}")# a write is given six seconds. The first has them, the second not, or the page would give up before it has gone round
    x=await stepcell(b,1); await cell(b,*x); await until(lambda:sets('bob'),'bob moves once ann’s lease is over',12); await idle(b); await b.context.close()
    await until(lambda:sets('ann'),'ann’s second try',15); new=copy(); assert new['foes'][0]['hp']==83 and spot(new)==x,'the second try is made on top of bob’s move'
    if heard:# her listener hands her the second try before it goes silent again: what she holds is then no newer than what she sent, and must not be put back with a new f either
        st.deaf.discard('ann'); await until(lambda:_is(a.evaluate("()=>T.S().f"),new['f']),'ann hears her second try',8); await asyncio.sleep(.1); st.deaf.add('ann'); await asyncio.sleep(.1)
    if errors: st.fault('ann','acquire','gate',till=g3)# her next round waits until the first write has landed
    else: await a.evaluate("()=>window.__skip(4100)")# by her clocks the lease is over, and the answer has not come
    if kind=='mate':# and so it is for the store: cat moves, on top of the second try. Cat's page will have something to put back, and is held up until ann is done
        over(); y=await stepcell(k,2); await cell(k,*y); await until(lambda:sets('cat'),'cat’s move'); await idle(k); await until(lambda:not st.open.get('cat'),'calls still open'); top=copy(); assert spot(top,2)==y and top['f']>new['f']; over(); st.fault('cat','acquire','gate',till=g3)
    g1.set(); await until(lambda:len(sets('ann'))>1,'the late write lands'); assert D(c)['f']<new['f'] and spot(D(c))!=x; (g3 if errors else g2).set(); await idle(a)
    if kind=='mate': g3.set(); await until(lambda:D(c)['f']>top['f'],lambda:f'cat’s move is gone from the store and stays gone: {st.log[n:]}',8); d=await converged(c,k); assert spot(d,2)==y,'cat’s move was overwritten'
    else: await until(lambda:spot(D(c))==x,lambda:f'bob’s move is gone from the store and stays gone: {st.log[n:]}',6); d=await converged(c,a); assert d==new and len(sets('ann'))==3,f'the second try, sent once more as it was: {st.log[n:]}'
    assert spot(d)==x and d['foes'][0]['hp']==83 and d['heroes'][0]['ap']==1,'both moves, once each'; t=(await said(a)).count('Connection trouble'); assert t==1+errors,f'{t} errors: not the way this case is about'
    st.deaf.discard('ann'); await asyncio.sleep(1.6); assert D(c) is d,f'nothing more to write: {st.log[n:]}'; await converged(c,*here); assert await adrift()==(kind=='mute'),'only a write without an answer is still on its way, and that one is, whatever the store holds'
    g2.set(); await until(lambda:_is(adrift(),False),'the answer has come'); assert st.overlap==[('ann',p)]*(1+(kind=='mute')),'the second try, while the first had no answer'; st.overlap.clear()
    for q in here: await q.context.close()
# What that look costs. An ordinary action on a calm link arms nothing and asks the store for nothing more, alone or straight after another player's move.
# A listener that is merely behind (the copy from before the write, after it went out, and then silence) costs one look under the lease, and nothing is written
async def calm():
    c='calm1'; a,b=[await browser_page(w) for w in('ann','bob')]; await party(c,a,b,edit=lambda s:[h.update(ap=9,mp=9) for h in s['heroes']]); p='g/'+c; ops=lambda n:[x[2] for x in st.calls[n:] if x[1]=='ann']; armed=lambda:asyncio.gather(*[q.evaluate("()=>window.__armed") for q in(a,b)])
    for q in(a,b): await q.evaluate("()=>{const t=setTimeout;window.__armed=0;window.setTimeout=(f,ms,...k)=>{if(f.name==='putBack')window.__armed++;return t(f,ms,...k)}}")
    for i in range(6):
        if i%2: n=len(st.log); await cell(b,*(await stepcell(b,1))); await until(lambda:any(x[:2]==('bob','set') for x in st.log[n:]),'bob’s move')# ann presses while bob's lease still runs
        n=len(st.calls); await strike(a); await idle(a); await idle(b); await converged(c,a,b); o=ops(n); assert o==['acquire','get','set','acquire'] if not i%2 else [k for k in o if k!='acquire']==['get','set'],f'{i}: {o}'
    n=len(st.calls); await asyncio.sleep(1.8); assert len(st.calls)==n and await armed()==[0,0],f'an ordinary action must leave nothing to look into: {await armed()}, {st.calls[n:]}'
    old=json.loads(json.dumps(D(c))); sub=next(x for x in st.subs if x['page']==a and x['path']==p); g=asyncio.Event(); st.fault('ann','set','held',till=g); st.deaf.add('ann'); n=len(st.log); await strike(a); await until(lambda:st.log[n:] and st.log[-1][:2]==('ann','set'),'the write lands')
    await a.evaluate("([i,v])=>window.__deliver(i,v)",[sub['id'],dict(id=c,exists=True,data=old,fromCache=False)]); m=len(st.calls); g.set(); await idle(a); await until(lambda:'get' in ops(m),'the page does not look',5); await idle(a); await asyncio.sleep(.3)
    assert ops(m)==['acquire','acquire','get','acquire'] and len(st.log[n:])==len([x for x in st.log[n:] if x[1]=='lease'])+1,f'one look and no write: {ops(m)}, {st.log[n:]}'; d=await converged(c,a); assert d['rev']==old['rev']+1
    st.deaf.discard('ann'); await asyncio.sleep(1.8); assert ops(m)==['acquire','acquire','get','acquire'] and await armed()==[1,0]; await converged(c,a,b); await a.context.close(); await b.context.close()
# The same listener that is behind, for a player who has just taken their only hero out of the party room. They are no member any more, so nothing is looked into under the lease.
# The copy from before the write is a reason to ask the store and nothing else. Shown, it would put the hero back on the page and say that the move was lost, while the store holds the removal
async def behind():
    c='behin'; b=await browser_page('bob'); await room(c,TWO,b); p='g/'+c; old=json.loads(json.dumps(D(c))); sub=next(x for x in st.subs if x['page']==b and x['path']==p); g=asyncio.Event(); st.fault('bob','set','held',till=g); st.deaf.add('bob'); n=len(st.log); sets=lambda:[x for x in st.log[n:] if x[:2]==('bob','set')]
    look=lambda:b.evaluate("()=>[T.S().heroes.map(h=>h.name),(()=>{const t=document.querySelector('#toast');return t.hidden?'':t.textContent})()]"); assert (await look())[0]==['Brann','Tove']
    await b.click('.hc .x'); await until(sets,'the write lands'); await b.evaluate("([i,v])=>window.__deliver(i,v)",[sub['id'],dict(id=c,exists=True,data=old,fromCache=False)]); m=len(st.calls); g.set(); await idle(b); t=time.time()
    while time.time()<t+7.5: v=await look(); assert v[0]==['Brann'] and 'lost' not in v[1] and names(c)==['Brann'],f'{time.time()-t:.1f} s after the answer: the page shows {v}, the store {names(c)}'; await asyncio.sleep(.25)
    o=[x[2] for x in st.calls[m:] if x[1]=='bob']; assert len(sets())==1 and o.count('get')==1 and o.count('set')==0,f'one question and no write: {o}, {st.log[n:]}'; st.deaf.discard('bob'); await converged(c,b); await quiet(b); await b.context.close()
    # A member looks under the lease. When that gets no answer, the copy from before the write is not shown either: the page keeps its own state and asks the store once
    c='behi2'; a=await browser_page('ann'); await party(c,a); p='g/'+c; old=json.loads(json.dumps(D(c))); sub=next(x for x in st.subs if x['page']==a and x['path']==p); g=asyncio.Event(); st.fault('ann','set','held',till=g); st.deaf.add('ann'); n=len(st.log)
    look=lambda:a.evaluate("()=>[T.S().rev,(()=>{const t=document.querySelector('#toast');return t.hidden?'':t.textContent})()]"); await strike(a); await until(lambda:st.log[n:] and st.log[-1][:2]==('ann','set'),'the write lands')
    await a.evaluate("([i,v])=>window.__deliver(i,v)",[sub['id'],dict(id=c,exists=True,data=old,fromCache=False)]); m=len(st.calls); st.fault('ann','acquire','throw',times=99); g.set(); await idle(a); await until(lambda:a.evaluate("()=>T.busy()"),'the page does not look',5); await a.evaluate("()=>window.__skip(15000)"); await idle(a)
    await until(lambda:[x for x in st.calls[m:] if x[1:3]==('ann','get')],'the store is not asked',5); await asyncio.sleep(.5); o=[x[2] for x in st.calls[m:] if x[1]=='ann']; assert await look()==[old['rev']+1,''] and o.count('get')==1 and 'set' not in o,f'{await look()}, {o}'
    st.faults.clear(); st.deaf.discard('ann'); d=await converged(c,a); assert d['rev']==old['rev']+1; await quiet(a); await a.context.close()
# This file's own promise: a listener that throws fails the run. The store used to drop such a listener without a word
async def thrower():
    e=await browser_page('eve'); await e.goto(URL); await e.evaluate("async()=>{(await claude.use('db')).doc('g/throw').onSnapshot(()=>{throw new Error('boom')})}"); mine=lambda x:x.startswith('eve: a listener threw: Error: boom')
    await until(lambda:any(map(mine,errs)),'a listener that throws must be reported'); errs[:]=[x for x in errs if not mine(x)]; await e.context.close()

# ---------------- errors
async def errors():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('error',a,b,edit=lambda s:s['heroes'][0].update(ap=9)); hp=90; n=0
    for op,kind,k in(('acquire','throw',{}),('get','throw',{}),('set','throw',{}),('set','lost',{}),('get','stale',{}),('acquire','throw',{'code':'resource_exhausted'}),('set','throw',{'code':'something_new'})):
        await until(lambda:not st.open.get('ann'),'calls still open'); st.fault('ann',op,kind,**k); await strike(a); await sees(a,'Connection trouble, trying again'); await idle(a); d=await converged('error',a,b); hp-=7; n+=1; assert d['foes'][0]['hp']==hp and d['heroes'][0]['ap']==9-n,f'{op} {kind}: not exactly once: {d["foes"][0]["hp"]} for {hp}, {d["heroes"][0]["ap"]} AP, {st.log[-8:]}, {d["log"][-3:]}'; assert await net(a)==''
    # an answer that cannot get better is reported at once
    st.fault('ann','set','throw',code='quota_exceeded'); await strike(a); await toast(a,'storage is full, so nothing was saved. Ask the owner'); await idle(a); d=await converged('error',a,b); assert d['foes'][0]['hp']==hp
    # a listener that dies is replaced, or explained
    await st.end('ann','unavailable'); await sees(a,'Connection trouble'); await cell(b,*(await stepcell(b,1))); await idle(b); await converged('error',a,b); assert await net(a)==''
    await st.end('ann','revoked'); await sees(a,'Reload the page'); assert (await S(a))['rev']==D('error')['rev']
    # the party disappears
    st.put('g/error',None); await until(lambda:b.evaluate("()=>!document.querySelector('#wait').hidden&&document.querySelector('#waitt').textContent.includes('No party called ERROR')"),'bob must be told'); await b.click('#waitb'); assert await b.locator('#home').is_visible()
    await strike(a); await until(lambda:a.locator('#wait').is_visible(),'ann finds out when she acts'); await a.evaluate("()=>{location.hash='party-no/such'}"); await until(lambda:a.evaluate("()=>document.querySelector('#waitt').textContent.includes('not a party code')"),'bad code')
    await a.context.close(); await b.context.close()
# A write that never answers, and one that lands after the page has already given up on it and saved again: the move counts once either way
async def mute():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('mutes',a,b)
    for f in(dict(kind='slow',wait=7.2),dict(kind='hang')):
        hp=D('mutes')['foes'][0]['hp']; n=len(st.log); await until(lambda:not st.open.get('ann'),'calls still open'); st.fault('ann','set',**f); await strike(a); await sees(a,'Connection trouble'); await idle(a); assert D('mutes')['foes'][0]['hp']==hp-7
        # converged() would look twice, and the slow write may land in between
        if f['kind']=='slow': await until(lambda:sum(1 for x in st.log[n:] if x[0]=='ann' and x[1]=='set')>1,'the first write lands after all'); await asyncio.sleep(.1)
        d=await converged('mutes',a,b); assert d['foes'][0]['hp']==hp-7
    # so slow that the lease would be nearly over before the write: nothing is written under it, a longer one is asked for first
    hp=D('mutes')['foes'][0]['hp']; s=D('mutes'); s['heroes'][0]['ap']=2; s['rev']+=1; st.put('g/mutes',s); await converged('mutes',a,b); await asyncio.sleep(.3); n=len(st.log); st.fault('ann','acquire','slow',wait=1.2); st.fault('ann','get','slow',wait=1.2); await strike(a); await idle(a); d=await converged('mutes',a,b)
    assert d['foes'][0]['hp']==hp-7 and [x[1] for x in st.log[n:] if x[0]=='ann'][:3]==['lease','lease','set'],st.log[n:]
    st.overlap.clear(); await a.context.close(); await b.context.close()
# No answer at all: the page gives up by itself, and is usable all the time and afterwards
async def silence():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('quiet',a,b); st.fault('ann','get','hang',times=99); t=time.time(); await strike(a); await sees(a,'Connection trouble'); await a.locator('.prow').nth(1).click(); assert 'Tove' in await a.text_content('#selcard'); await toast_after(a,'nothing was saved',19); took=time.time()-t; assert took<18,took; await idle(a)
    st.faults=[f for f in st.faults if f['who']!='ann' or f['times']<50]; await a.locator('.prow').nth(0).click(); await strike(a); await idle(a); d=await converged('quiet',a,b); assert d['foes'][0]['hp']==83
    await a.context.close(); await b.context.close()
async def toast_after(pg,text,t): await until(lambda:pg.evaluate("t=>{const e=document.querySelector('#toast');return !e.hidden&&e.textContent.includes(t)}",text),f'no toast {text!r}',t)
async def offline():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('offln',a,b); await a.context.set_offline(True); st.down.add('ann'); await sees(a,'You are offline'); x=await stepcell(b,1); await cell(b,*x); await idle(b); await strike(a); await sees(a,'Connection trouble'); assert (await S(a))['rev']<D('offln')['rev']
    await asyncio.sleep(1.5); st.down.discard('ann'); await a.context.set_offline(False); await idle(a); d=await converged('offln',a,b); assert d['foes'][0]['hp']==83 and [d['heroes'][1]['x'],d['heroes'][1]['y']]==x and await net(a)==''
    # leaving in the middle of a save: home stays home
    st.fault('ann','get','slow',wait=.6); await strike(a); await a.evaluate("()=>{location.hash=''}"); await asyncio.sleep(1); assert await a.locator('#home').is_visible(); await join('offln',a); await strike(a); await idle(a); assert (await converged('offln',a,b))['foes'][0]['hp']==76
    # a copy from an earlier visit comes first, then the real thing. An old confirmed copy out of order changes nothing
    old=json.loads(json.dumps(D('offln'))); await cell(b,*(await stepcell(b,1))); await idle(b); await converged('offln',a,b); st.cache['ann','g/offln']=dict(id='offln',exists=True,data=old); await a.reload(); await until(lambda:a.evaluate("()=>!!T.S()"),'reload'); await converged('offln',a,b); r=D('offln')['rev']
    x=next(x for x in st.subs if x['who']=='ann' and '/' in x['path']); st.send(x,dict(id='offln',exists=True,data=old,fromCache=False),0); await asyncio.sleep(1.8); await converged('offln',a,b); assert D('offln')['rev']==r,'a copy that is merely old must not cause a write'
    await a.context.close(); await b.context.close()

# ---------------- who may play at all
async def access():
    # the platform answers late, with null, or never
    a=await browser_page('ann',late=1500); st.put('g/acces',await fight('acces',TWO)); await a.goto(URL+'#party-acces'); assert await a.text_content('#waitt')=='Connecting…'; await until(lambda:a.locator('#game').is_visible(),'opens by itself'); await converged('acces',a); await a.context.close()
    a=await browser_page('ann',use='never'); await a.goto(URL); assert 'Connecting' in await a.text_content('#netnote'); await a.click('#newp'); await toast(a,'Still connecting'); await a.click('#solo'); await a.click('#addb'); await a.click('#startb'); assert await a.locator('#game').is_visible(); await a.context.close()
    a=await browser_page('ann',use='null'); await a.goto(URL+'#party-acces'); await until(lambda:a.evaluate("()=>document.querySelector('#waitt').textContent.includes('isn’t available')"),'null'); await a.click('#waitb'); assert 'isn’t available' in await a.text_content('#netnote'); await a.context.close()
    # a viewer who may only read: told by the platform, or found out by the first refused write
    st.ro|={'vic','val'}; v=await browser_page('vic',can=False); w=await browser_page('val',can=None); s=D('acces'); s['phase']='lobby'; s['rev']+=1; st.put('g/acces',s); await join('acces',v,w); n=len(st.log)
    assert await v.locator('#addb').is_disabled() and await v.locator('#startb').is_disabled(); await w.click('#addb'); await toast(w,'read-only'); await until(lambda:w.locator('#addb').is_disabled(),'the form closes'); assert len(st.log)==n and len(D('acces')['heroes'])==2
    # a newer state, then an older one: a viewer has no say, so after a while the page follows the store
    s=D('acces'); t=dict(s,rev=s['rev']+5); st.put('g/acces',t); await converged('acces',v,w); st.put('g/acces',s); await converged('acces',v,w); assert not [x for x in st.log if x[0] in('vic','val')]
    await v.context.close(); await w.context.close()

# ---------------- waiting for people
async def waiting():
    a,b=[await browser_page(w) for w in('ann','bob')]; three=TWO+[['rogue','Sly','bob'],['mage','Ilsa','cat']]; await party('waits',a,b,heroes=three); skip=lambda p,ms:p.evaluate("m=>window.__skip(m)",ms); btn=a.locator('[data-fk=endnow]')
    t=await b.text_content('#turnbox'); assert '2 more players still to end their turn' in t and 'Brann' in t and 'Ilsa' in t and 'Sly' not in t,t
    await a.click('[data-fk=end]'); await a.wait_for_timeout(450); await a.click('[data-fk=endyes]'); await until(lambda:D('waits')['ready'],'ended'); await converged('waits',a,b); assert await a.locator('.wl li').all_text_contents()==['Tove, Sly','Ilsa']; assert await btn.is_disabled() and 'in 20 s' in await a.text_content('#turnbox')
    await skip(a,12000); await until(lambda:a.evaluate("()=>/in [78] s/.test(document.querySelector('#turnbox').textContent)"),'counts down'); await cell(b,*(await stepcell(b,1))); await idle(b); await converged('waits',a,b); assert await btn.is_disabled() and re.search(r'in (20|19) s',await a.text_content('#turnbox')),'a partner who is playing starts the wait again'
    await skip(a,21000); await until(btn.is_enabled,'the button opens',10); await a.screenshot(path='/tmp/hexdelve-o3_round.png'); await btn.click(); await until(lambda:D('waits')['round']==2,'the round is called'); d=await converged('waits',a,b); assert not d['away'],'a short wait marks nobody away'
    # the partner has just acted, and this page has not heard of it yet: the round goes on, and the wait starts again. An older page doesn't say what it saw
    await a.click('[data-fk=end]'); await a.wait_for_timeout(450); await a.click('[data-fk=endyes]'); await until(lambda:D('waits')['ready'],'ended'); await converged('waits',a,b); next(x for x in st.subs if x['page']==a and x['path']=='g/waits')['task'].cancel()
    await cell(b,*(await stepcell(b,1))); await idle(b); await skip(a,21000); await until(btn.is_enabled,'the button opens',10); await btn.click(); await idle(a); d=await converged('waits',a,b); assert d['round']==2,'the round must not end over a partner who has just acted'; await toast(a,'Somebody has just acted, so the round goes on'); assert await btn.is_disabled() and re.search(r'in (20|19) s',await a.text_content('#turnbox')),'cut off'
    assert await a.evaluate("()=>T.act({t:'force',r:2,now:Date.now()})"),'an older page may still end the round'; await until(lambda:D('waits')['round']==3,'the round is called'); await converged('waits',a,b)
    # everyone but the player who left has fallen. 'cat' never comes back; 'dan' has no hero here
    def falls(s):
        for h in s['heroes'][:3]: h.update(down=True,hp=0,ap=0,mp=0)
        s['heroes'][3].update(hp=400,mhp=400)
    x=await browser_page('dan'); await party('gone1',a,b,x,heroes=three,edit=falls); t=await a.text_content('#turnbox'); assert 'Your heroes have fallen' in t and 'Ilsa' in t and await btn.is_disabled() and re.search(r'1:\d\d|2:00',t),t; await a.screenshot(path='/tmp/hexdelve-o4_fallen.png',full_page=True)
    r=D('gone1')['rev']; await a.evaluate("()=>T.act({t:'force',r:1,now:Date.now()})"); assert D('gone1')['rev']==r,'not before two minutes'; await x.evaluate("()=>T.act({t:'force',r:1,now:Date.now()+1e9})"); await x.evaluate("()=>T.act({t:'end',r:1})"); assert D('gone1')['rev']==r and await x.locator('#turnbox .btn').count()==0,'a stranger has no say'
    await skip(a,60000); await asyncio.sleep(1.1); assert await btn.is_disabled(); await skip(a,61000); await until(btn.is_enabled,'two minutes are over',10); await btn.click(); await until(lambda:D('gone1')['round']==2,'the round goes on'); d=await converged('gone1',a,b,x); assert d['away']=={'cat':True}
    # from then on nobody has to wait two minutes a round
    await until(btn.is_enabled,'no second wait',10); await btn.click(); await until(lambda:D('gone1')['round']==3,'again'); await converged('gone1',a,b,x)
    # the player who was gone comes back and is waited for again
    k=await browser_page('cat'); await join('gone1',k); assert 'End turn' in await k.text_content('#turnbox'); s=await stepcell(k,3); await cell(k,*s); await idle(k); d=await converged('gone1',a,b,k,x); assert not d['away'] and await btn.is_disabled()
    # a party left twenty hours ago: the two minutes count from opening it, not from a time another device wrote down
    def old(s): falls(s); s['at']-=72000000
    u,v=[await browser_page(w) for w in('ann','cat')]; await party('older',u,v,heroes=three,edit=old); late=u.locator('[data-fk=endnow]'); assert await late.is_disabled(); await skip(u,21000); await asyncio.sleep(1.2); assert await late.is_disabled() and not D('older')['away'],'a player who just came back is not away'
    for p in(a,b,x,k,u,v): await p.context.close()

# ---------------- one player in two tabs, and a phone that sleeps
async def tabs():
    a=await browser_page('ann'); b=await browser_page('bob'); await party('twice',a,b,heroes=TWO+[['mage','Ilsa','ann']]); c=await second(a,'ann, tab 2'); await join('twice',c); assert await c.evaluate("()=>window.claude.use('user').then(u=>u.id())")=='ann' and 'End turn' in await c.text_content('#turnbox')
    await c.locator('.prow').nth(2).click(); x=await stepcell(c,2); await asyncio.gather(strike(a),cell(c,*x)); await asyncio.gather(idle(a),idle(c)); d=await converged('twice',a,b,c); assert d['foes'][0]['hp']==83 and [d['heroes'][2]['x'],d['heroes'][2]['y']]==x and d['rev']==12,'each tab’s action counts, once'
    await a.close(); x=await stepcell(b,1); await cell(b,*x); await idle(b); await converged('twice',b,c); await c.context.close(); await b.context.close()
# The phone falls asleep between reading and writing. Its own clock has hardly moved when it wakes, but the lease is long over and bob has moved and left
async def asleep():
    a,b=[await browser_page(w) for w in('ann','bob')]; await party('sleep',a,b); await a.evaluate("()=>window.__sleep('get')"); await strike(a); await until(lambda:a.evaluate("()=>window.__asleep()"),'ann’s phone never fell asleep'); n=len(st.log); await asyncio.sleep(4.3)
    x=await stepcell(b,1); await cell(b,*x); await idle(b); await until(lambda:D('sleep')['rev']==11,'bob’s move'); await b.context.close(); await a.evaluate("()=>window.__wake()"); await idle(a); d=await converged('sleep',a); assert [d['heroes'][1]['x'],d['heroes'][1]['y']]==x,f'bob’s move was overwritten: {st.log[n:]}'; assert d['foes'][0]['hp']==83 and d['rev']==12; await a.context.close()
# ---------------- a store that keeps quiet, and lines that must not stay for ever
async def patience():
    async def wifi():# the network is back, the store a little later, and nobody has played meanwhile, so the listener has nothing to say
        a=await browser_page('ann'); await party('wifis',a); await a.evaluate("()=>{const t=setTimeout;window.setTimeout=(f,ms,...k)=>t(f,ms===30000?1000:ms,...k)}"); await a.context.set_offline(True); await sees(a,'You are offline'); st.fault('ann','get','throw',times=9); await a.context.set_offline(False); await sees(a,'can’t be reached'); await until(lambda:_is(net(a),''),'the line must go once the store answers, at the fourth look',12); await a.context.close()
    async def _is(f,x): return await f==x
    async def dying():# the store turns the listener away each time, after a copy from an earlier visit
        b=await browser_page('bob'); s=await party('dying',b); st.cache['bob','g/dying']=dict(id='dying',exists=True,data=s); own=NOW.get(); sub,t=own.sub,[]
        def brief(page,who,*k):
            sub(page,who,*k)
            if who=='bob': own.subs[-1]['task'].cancel(); t.append(time.time()); own.subs[-1]['task']=asyncio.ensure_future(turned(page,k[0]))
        async def turned(page,i):
            try: await page.evaluate("([i,v])=>window.__deliver(i,v)",[i,dict(own.cache['bob','g/dying'],fromCache=True)]); await asyncio.sleep(.1); own.subs[:]=[x for x in own.subs if x['page']!=page]; await page.evaluate("i=>window.__fail(i,'unavailable')",i)
            except PWError: pass# the page is closed
        own.sub=brief; await own.end('bob','unavailable'); await until(lambda:len(t)>2,'three tries'); assert t[2]-t[1]>3.5,f'the tries must get rarer: {[round(y-x,1) for x,y in zip(t,t[1:])]}'; del own.sub; await b.context.close()
    async def listing():
        st.put('g/lobby',dict(await fight('lobby',TWO),phase='lobby',created=int(time.time()*1000))); st.down.add('cat'); c=await browser_page('cat'); await c.goto(URL); box=lambda:c.text_content('#open'); await until(lambda:any(x['who']=='cat' for x in st.subs),'the list is asked for')
        await c.evaluate("()=>window.__deliver(1,{docs:[],fromCache:true})"); assert 'Looking for parties' in await box(),'an unconfirmed empty list says nothing'; await until(lambda:_in(box,'can’t be listed right now'),'a list that never comes'); st.down.discard('cat'); await until(lambda:_in(box,'LOBBY'),'the list comes after all'); await c.context.close()
    async def _in(f,x): return x in await f()
    await asyncio.gather(wifi(),dying(),listing())

# ---------------- the party room: leaving it, being taken out of it, and the way back
async def room(c,heroes,*pgs,by='ann',**o):# a party room started by ann
    s=await node("const S=L.newState(%s,'ann');for(const [k,n,o] of %s)L.apply(S,o,{t:'add',cls:k,name:n});S.rev=5;console.log(JSON.stringify(S))"%(json.dumps(c),json.dumps(heroes))); s.update(by=by,**o); s={k:v for k,v in s.items() if v is not None}; st.put('g/'+c,s); await join(c,*pgs); return s
names=lambda c:[h['name'] for h in D(c)['heroes']]
home=lambda pg:until(lambda:pg.locator('#home').is_visible(),f'{pg.who} never got home')
async def backs(pg): return await pg.evaluate("()=>document.querySelector('#minebox').hidden?[]:[...document.querySelectorAll('#mine button')].map(b=>b.textContent)")
async def quiet(pg): assert await pg.evaluate("()=>{const t=document.querySelector('#toast');return t.hidden||t.textContent}") is True,'nothing to say'
async def goodbye():
    a,b=await browser_page('ann'),await browser_page('bob',(375,667)); await room('bye22',TWO+[['rogue','Sly','bob']],a,b)
    await b.tap('#leave'); await home(b); await quiet(b); d=await converged('bye22',a); assert names('bye22')==['Brann'] and d['rev']==6 and await backs(b)==[] and await a.locator('#lout').is_hidden(),'both heroes go along, in one go'
    # nothing of one's own there: nothing to save
    await join('bye22',b); await b.tap('#leave'); await home(b); assert D('bye22')['rev']==6
    # what cannot be saved keeps nobody
    async def again(): await join('bye22',b); await b.tap('#addb'); await until(lambda:len(D('bye22')['heroes'])==2,'bob adds a hero'); await idle(b)
    await again(); st.fault('bob','set','throw',code='quota_exceeded'); await b.tap('#leave'); await toast(b,'You left, but your heroes are still in party BYE22.'); await home(b); await b.screenshot(path='/tmp/hexdelve-o5_left_mobile.png'); assert len(D('bye22')['heroes'])==2 and await backs(b)==['Go back to BYE22'] and await b.text_content('#where')=='Co-op dungeon crawl','the way back stays open'
    # another player has the lease for a moment. Who presses again meanwhile does not leave the heroes behind, and is told what is going on
    await quiet_soon(b); await join('bye22',b); st.leases['lk/bye22']=('ghost',time.time()+1.6); await b.evaluate('()=>{window.__said=[]}'); await b.tap('#leave'); await sees(b,'Leaving the party'); await asyncio.sleep(1); assert await b.locator('#lobby').is_visible() and await net(b)!=''; await b.tap('#leave'); await home(b); await quiet(b); assert names('bye22')==['Brann'],'an impatient press must not abandon the hero'
    # what is still being saved comes first: a hero just added goes along, one just removed is gone, and a run just begun keeps them
    await join('bye22',b); st.fault('bob','set','slow',wait=1); await b.tap('#addb'); await b.tap('#leave'); assert await b.locator('#lobby').is_visible(); await home(b); await quiet(b); await asyncio.sleep(.5); assert names('bye22')==['Brann'] and await backs(b)==[],'a hero just added must not stay behind'
    await again(); st.fault('bob','set','slow',wait=.6); await b.tap('.hc .x'); await b.tap('#leave'); await home(b); await quiet(b); assert names('bye22')==['Brann']
    await again(); idle_=json.loads(json.dumps(D('bye22'))); st.fault('bob','set','slow',wait=.6); await b.tap('#startb'); await b.tap('#leave'); await toast(b,'are still in party BYE22'); await home(b); assert D('bye22')['phase']=='play' and len(D('bye22')['heroes'])==2 and await backs(b)==['Go back to BYE22']; st.put('g/bye22',dict(idle_,rev=D('bye22')['rev']+1,f=D('bye22')['f'])); await converged('bye22',a)
    # no answer at all: a press after two and a half seconds goes at once. Before that, presses count as one. The same while the hero is still being added, and not on screen yet
    for adding in(False,True):
        await join('bye22',b); await idle(b)
        if adding: await b.tap('#leave'); await home(b); await join('bye22',b)
        st.fault('bob','get','hang',times=99)
        if adding: await b.tap('#addb')
        t=time.time(); await b.evaluate("()=>{const l=document.querySelector('#leave');l.click();l.click()}"); await asyncio.sleep(1.2); await b.tap('#leave'); assert await b.locator('#lobby').is_visible() and await net(b)!=''; await asyncio.sleep(max(0,t+2.7-time.time())); await b.tap('#leave'); await home(b); assert time.time()-t<6; await toast(b,'may still be in party BYE22'); await until(lambda:_is(net(b),''),'the line goes'); st.faults.clear(); await quiet_soon(b)
    await again()
    # leaves at the very moment the run starts: the heroes are in it, so they stay
    await join('bye22',b); run=await node("const S=%s;L.apply(S,'ann',{t:'start'});S.rev++;S.fx=[];console.log(JSON.stringify(S))"%json.dumps(D('bye22'))); st.fault('bob','acquire','slow',wait=1); await b.tap('#leave'); st.put('g/bye22',run); await toast(b,'are still in party BYE22'); await home(b); assert len(D('bye22')['heroes'])==2
    # a run in progress: the way home and a closed page change nothing
    await join('bye22',b); r=D('bye22')['rev']; assert await b.locator('#quit').text_content()=='' and not await b.evaluate("()=>T.act({t:'lobby'})") and not await b.evaluate("()=>T.act({t:'leave'})"),'a run with others can’t be given up'; await b.tap('.brand'); await home(b); await quiet_soon(b); assert D('bye22')['rev']==r and len(D('bye22')['heroes'])==2 and await backs(b)==['Go back to BYE22']
    await b.context.close(); s=dict(D('bye22'),phase='lobby',rev=r+1); st.put('g/bye22',s); await converged('bye22',a); await a.close(); await asyncio.sleep(.3); assert D('bye22')==s
async def quiet_soon(pg): await pg.evaluate("()=>{document.querySelector('#toast').hidden=true}"); await asyncio.sleep(.2); await quiet(pg)
async def taken():
    a,b,c=await browser_page('ann',(375,667)),await browser_page('bob'),await browser_page('cat'); await a.goto(URL); await until(lambda:a.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online'); await a.tap('#newp'); await a.wait_for_selector('#lobby:not([hidden])'); p=(await a.text_content('#lcode')).lower(); assert D(p)['by']=='ann'
    await join(p,b,c); gone='taken out of the party by the player who started it'
    async def add(pg,n,k='knight'): await pg.click(f'.cls[data-k={k}]'); await pg.fill('#hname',n); await pg.click('#addb'); await until(lambda:n in names(p),n+' is added'); await idle(pg)
    for pg,n in((b,'<b>Bo</b>'),(b,'Sly'),(c,'Tove'),(a,'Brann')): await add(pg,n)
    await converged(p,a,b,c); x=lambda pg,n:pg.locator('.hc',has_text=n).locator('.x'); assert [await pg.locator('.hc .x').count() for pg in(a,b,c)]==[4,2,1]; assert await a.evaluate("()=>[...document.querySelectorAll('.hc .x')].every(b=>b.getBoundingClientRect().height>=44&&b.getBoundingClientRect().width>=44)"),'small touch targets'
    # two taps, not a double tap, and within four seconds
    await a.evaluate("()=>{const t=performance.now();performance.now=()=>t}"); bo=x(a,'Bo'); r=D(p)['rev']; await bo.tap(); assert await bo.get_attribute('aria-label')=='Tap again to remove <b>Bo</b>' and 'Tap × again' in await a.locator('.hc.ask').text_content(); await a.screenshot(path='/tmp/hexdelve-o6_remove_mobile.png',full_page=True); await bo.tap(); await asyncio.sleep(.3); assert D(p)['rev']==r and len(names(p))==4,'a double tap must not remove'
    await a.evaluate("()=>{const t=performance.now()+450;performance.now=()=>t}"); await bo.tap(); await until(lambda:len(names(p))==3,'the second tap'); await a.evaluate("()=>{delete performance.now}"); await idle(a); await converged(p,a,b,c)
    line=b.locator('#lout'); assert await line.text_content()==f'Your hero was {gone}. You can add heroes again.' and await line.is_visible(); assert gone in await b.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#saylog').textContent),200))"); await b.screenshot(path='/tmp/hexdelve-o7_removed_desktop.png')
    for pg in(a,c): assert await pg.locator('#lout').is_hidden()
    await x(a,'Sly').tap(); await asyncio.sleep(4.2); assert await a.locator('.hc.ask').count()==0 and 'Sly' in names(p); await x(a,'Sly').tap(); await asyncio.sleep(.45); await x(a,'Sly').tap(); await until(lambda:'Sly' not in names(p),'Sly'); await converged(p,a,b,c); assert 'Your 2 heroes were' in await line.text_content()
    await add(b,'Bob'); assert await line.is_hidden(); await x(a,'Brann').tap(); await until(lambda:'Brann' not in names(p),'one’s own hero goes at once'); await converged(p,a,b,c)
    # one's own removal is no news, in this tab or another
    d=await second(b,'bob'); await join(p,d); await add(d,'Dora','mage'); await converged(p,b,d); await x(b,'Dora').click(); await until(lambda:'Dora' not in names(p),'Dora'); await converged(p,b,d)
    for pg in(b,d): assert await pg.locator('#lout').is_hidden()
    # taken out in two tabs, and added again in one: the line goes in both
    e=await second(b,'bob'); await join(p,e); await x(a,'Bob').tap(); await asyncio.sleep(.45); await x(a,'Bob').tap(); await until(lambda:'Bob' not in names(p),'Bob'); await converged(p,b,e)
    for pg in(b,e): assert await pg.locator('#lout').is_visible()
    await add(e,'Bob'); await converged(p,b,e)
    for pg in(b,e): assert await pg.locator('#lout').is_hidden(),'the line must go in both tabs'
    await e.close()
    # only the player who started the party: not for the asking
    r=D(p)['rev']; i=next(h['id'] for h in D(p)['heroes'] if h['owner']=='cat'); assert not await b.evaluate("id=>T.act({t:'rm',id})",i); assert D(p)['rev']==r
    # taken out while away: told on coming back, once. Also when the run has begun meanwhile
    async def kick(n): await x(a,n).tap(); await asyncio.sleep(.45); await x(a,n).tap(); await until(lambda:n not in names(p),n)
    await d.close(); b=await anew(b); line=b.locator('#lout'); await kick('Bob'); await b.goto(URL); await until(lambda:_is(backs(b),['Go back to '+p.upper()]),'the list'); await b.click('#mine button'); await until(line.is_visible,'told on coming back'); assert f'Your hero was {gone}' in await line.text_content(); await b.reload(); await until(lambda:b.locator('#lobby').is_visible(),'again'); await converged(p,b); assert await line.is_hidden()
    await add(b,'Back'); b=await anew(b); await kick('Back'); assert await a.locator('#startb').is_disabled(),'ann has no hero left there'; await c.click('#startb'); await until(lambda:D(p)['phase']=='play','started'); await join(p,b); assert gone in await b.text_content('#hint') and 'You’re watching this run' in await b.text_content('#hint'); await b.screenshot(path='/tmp/hexdelve-o8_removed_run.png')
    # a party whose maker is not known: to each their own
    await room('nobdy',TWO,a,b,by=None); assert 'by' not in D('nobdy') and [await pg.locator('.hc .x').count() for pg in(a,b)]==[1,1]; i=D('nobdy')['heroes'][1]['id']; assert not await a.evaluate("id=>T.act({t:'rm',id})",i) and len(names('nobdy'))==2
    for pg in(a,b,c): await pg.context.close()
async def _is(f,x): return await f==x
# The first copy comes from an earlier visit and the store then confirms it, unchanged, a second and a half later
async def confirmed():
    b=await browser_page('bob'); lout=b.locator('#lout'); R=TWO+[['rogue','Sly','bob']]; own=NOW.get(); list_=lambda:b.evaluate("()=>JSON.parse(localStorage.getItem('hexdelve-parties')||'[]').map(p=>p.c+p.h.length)")
    async def visit(c): st.cache['bob','g/'+c]=json.loads(json.dumps(st.snap('g/'+c))); own.lag=lambda:1.5; await b.evaluate("h=>{location.hash=h}",'party-'+c); await until(lambda:b.evaluate("c=>!!T.S()&&T.S().code===c",c),'the copy'); del own.lag
    async def ann(c,js): st.put('g/'+c,await node("const S=%s;%s;S.rev++;S.did=['zz'];S.fx=[];console.log(JSON.stringify(S))"%(json.dumps(D(c)),js)))
    async def away(c,by='ann'): await room(c,R,b,by=by); await b.click('.brand'); await home(b); assert await list_()==[c+'2']
    # taken out while away: one line, at once or on the confirmation, and the list follows
    await away('conf1'); await ann('conf1',"for(const n of['Tove','Sly'])L.apply(S,'ann',{t:'rm',id:S.heroes.find(h=>h.name===n).id})"); await visit('conf1'); await until(lambda:_is(list_(),[]),'the list is put right'); assert await lout.is_visible() and 'Your 2 heroes were' in await lout.text_content(),'one line for two heroes'; await b.click('.brand'); await home(b); assert await backs(b)==[]
    # gone with a leave that was not seen to land: no line, but the list is put right as well
    await away('conf2'); await ann('conf2',"L.apply(S,'bob',{t:'leave'})"); await visit('conf2'); assert await list_()==['conf22'],'an old copy alone proves nothing'; await until(lambda:_is(list_(),[]),'the list is put right'); assert await lout.is_hidden(); await b.click('.brand'); await home(b)
    # the confirmation itself disturbs nothing: not the second tap, nor the focus
    await away('conf3','bob'); await visit('conf3'); x=b.locator('.hc',has_text='Brann').locator('.x'); await x.click(); await b.evaluate("()=>{window.mark=document.querySelector('.hc.ask .x');mark.focus()}"); n=len(st.calls); await asyncio.sleep(1.9); assert await b.evaluate("()=>mark.isConnected&&document.activeElement===mark"),'the question and the focus must stay'; await x.click(); await until(lambda:names('conf3')==['Tove','Sly'],'the second tap counts'); await b.context.close()
async def wayback():
    b=await browser_page('bob',(375,667)); R=[['cleric','Tove','bob'],['knight','Brann','ann']]; keep=lambda f:b.evaluate("f=>localStorage.setItem('hexdelve-parties',f)",f if isinstance(f,str) else json.dumps(f)); kept=lambda:b.evaluate("()=>JSON.parse(localStorage.getItem('hexdelve-parties')||'[]')")
    online=lambda p:until(lambda:p.evaluate("()=>document.querySelector('#netnote').textContent.startsWith('Online')"),'never online')
    async def start(): nonlocal b; b=await anew(b); await b.goto(URL); await online(b)
    await start(); assert await b.locator('#minebox').is_hidden(); await room('back1',R,b); await b.tap('.brand'); await home(b); assert await backs(b)==['Go back to BACK1'] and 'of yours · last there just now' in await b.text_content('#mine')
    # after closing the page. The store is not asked about it
    await start(); n=len(st.calls); assert await backs(b)==['Go back to BACK1'] and await b.evaluate("()=>document.querySelector('#mine button').getBoundingClientRect().height>=44"); await b.evaluate("()=>document.querySelector('#minebox').scrollIntoView({block:'center'})"); await b.screenshot(path='/tmp/hexdelve-o9_back_mobile.png'); await asyncio.sleep(.3); assert len(st.calls)==n and [x['path'] for x in st.subs if x['page']==b]==['g']
    await b.set_viewport_size({'width':1280,'height':800}); await b.screenshot(path='/tmp/hexdelve-o9_back_desktop.png'); await b.set_viewport_size({'width':375,'height':667}); assert await b.evaluate("()=>document.documentElement.scrollWidth-innerWidth")<=0
    await b.tap('#mine button'); await until(lambda:b.locator('#lobby').is_visible(),'the party opens'); assert await b.text_content('#lcode')=='BACK1'
    # one without a hero of mine is not kept, nor one whose last hero I have removed
    await room('other',[['knight','Brann','ann']],b); await start(); assert await backs(b)==['Go back to BACK1']; await join('back1',b); await b.tap('.hc .x'); await until(lambda:names('back1')==['Brann'],'removed'); await idle(b); await b.tap('.brand'); await home(b); assert await backs(b)==[]
    # the last three, the newest first
    for c in('part1','part2','part3','part4','part2'): await room(c,R,b)
    await start(); assert await backs(b)==['Go back to '+c for c in('PART2','PART4','PART3')]
    # a party that is no more, and a run that is over
    st.put('g/part4',None); await b.tap('#mine .orow:nth-child(2) button'); await until(lambda:b.evaluate("()=>!document.querySelector('#wait').hidden&&document.querySelector('#waitt').textContent.startsWith('No party')"),'no such party'); await b.tap('#waitb'); await home(b); assert await backs(b)==['Go back to PART2','Go back to PART3']
    await party('part3',b,heroes=R); await b.tap('.brand'); await home(b); assert (await backs(b))[0]=='Go back to PART3','a run that goes on'; st.put('g/part3',dict(D('part3'),phase='lost',rev=99)); await join('part3',b); await until(lambda:b.locator('#over').is_visible(),'over'); assert len(await kept())==2; await b.evaluate("()=>{location.hash=''}"); await home(b); assert await backs(b)==['Go back to PART2']
    # two weeks, another player in the same browser, and anything odd in storage
    now=await b.evaluate('Date.now()'); day=864e5; e=lambda c,**o:{'c':c,'id':'bob','t':now,'h':['h1'],**o}
    for what,want in(([e('okay1',t=now-13.9*day),e('late1',t=now-14.1*day),e('hers1',id='ann'),e('okay2')],['OKAY1','OKAY2']),('{bad',[]),('null',[]),('7',[]),([None,7,e('<b>x'),e(['okay1']),e('okay3',t='x'),e('okay4',h=[]),e('okay5',h=None),e('okay6',id=None)],[])):
        await keep(what); await start(); assert await backs(b)==['Go back to '+c for c in want],what
    await keep([e('hers1',id='ann'),e('okay2')]); await room('part5',R,b); assert [p['c'] for p in await kept()]==['part5','hers1','okay2'],'what belongs to somebody else stays'
    await keep([e('okay1',t=now-3*day)]); await start(); assert '3 days ago' in await b.text_content('#mine')
    # narrow screens: the text keeps to two lines and the button goes below it
    await keep([e('wwwww',t=now-13*day,h=['h1','h2','h3']),e('mmmmm')]); await start()
    for w in(320,375):
        await b.set_viewport_size({'width':w,'height':667}); d=await b.evaluate("()=>[document.documentElement.scrollWidth-innerWidth,...[...document.querySelectorAll('#mine .orow')].map(r=>{const t=r.querySelector('span'),b=r.querySelector('button').getBoundingClientRect(),q=t.getBoundingClientRect();return[Math.round(q.height/parseFloat(getComputedStyle(t).lineHeight)),b.top>=q.bottom,b.right<=innerWidth]})]"); assert d[0]<=0 and all(n<=2 and below and inside for n,below,inside in d[1:]),f'{w}: {d}'; await b.locator('#minebox').screenshot(path=f'/tmp/hexdelve-o10_list_{w}.png')
    # another tab changes the list
    d=await second(b,'bob'); await d.goto(URL); await online(d); assert len(await backs(d))==2; await keep([]); await until(lambda:_is(backs(d),[]),'the other tab follows')
    # without online play, before it is there, and without storage
    for k in('null','never'): u=await browser_page('bob',use=k); await u.add_init_script("localStorage.setItem('hexdelve-parties',JSON.stringify([{c:'okay1',id:'solo',t:Date.now(),h:['h1']},{c:'okay1',id:'bob',t:Date.now(),h:['h1']}]))"); await u.goto(URL); await asyncio.sleep(.3); assert await backs(u)==[]; await u.context.close()
    u=await browser_page('bob'); await u.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('no','SecurityError')}})"); await u.goto(URL); await online(u); await room('part6',R,u); await u.click('.brand'); await home(u); assert await backs(u)==[]; await join('part6',u); await u.click('#leave'); await home(u); await until(lambda:names('part6')==['Brann'],'leaving works all the same'); await u.context.close(); await b.context.close()

# A hero was added and the connection dropped at once, so the page does not know of the hero. Leaving takes it along, or says what it can't know
async def doubted():
    async def case(c,back):
        b=await browser_page('bob'); await room(c,[TWO[0]],b); st.fault('bob','set','lost'); st.unsub(b,next(x['id'] for x in st.subs if x['page']==b and '/' in x['path'])); await b.click('#addb')
        await until(lambda:len(D(c)['heroes'])==2,'the hero is saved'); st.down.add('bob'); await b.evaluate("()=>window.__skip(14000)"); await toast(b,'The connection dropped while saving'); assert len((await S(b))['heroes'])==1; await b.evaluate("()=>{document.querySelector('#toast').hidden=true}")
        if back: st.down.clear(); await b.click('#leave'); await home(b); await quiet(b); assert names(c)==['Brann'],'the hero must not stay behind'# the leave read the store and found that very write in it, so it can't land again
        else: await b.click('#leave'); await asyncio.sleep(.1); assert await b.locator('#lobby').is_visible(); await b.evaluate("()=>window.__skip(2600)"); await b.click('#leave'); await home(b); await toast(b,'your heroes may still be in party '+c.upper()); st.down.clear()
        await b.context.close()
    await case('doub1',True); await case('doub2',False)
    # it was not saved, and a look at the store shows that: nothing left to ask for, so leaving is at once
    b=await browser_page('bob'); await room('doub3',[TWO[0]],b); await b.evaluate("()=>{const t=setTimeout;window.setTimeout=(f,ms,...k)=>t(f,ms===3000?500:ms,...k)}"); st.fault('bob','set','throw',times=99); n=len(st.calls); await b.click('#addb'); await until(lambda:any(x[1:3]==('bob','set') for x in st.calls[n:]),'a try'); await b.evaluate("()=>window.__skip(14900)"); await toast(b,'The connection dropped while saving')
    n=len(st.calls); await until(lambda:any(x[1:3]==('bob','get') for x in st.calls[n:]),'the look'); await asyncio.sleep(.3); await until(lambda:not st.open.get('bob'),'calls still open'); n=len(st.calls); await b.click('#leave'); await home(b); assert 'may still be' not in await b.text_content('#toast') and await backs(b)==[],'a write the store refused is not on its way'; await quiet_soon(b); assert len(st.calls)==n and names('doub3')==['Brann']; await b.context.close()
# A hero is added, the write gets no answer and the second try saves it. The player leaves, and the first write lands when they are gone. Nobody else has the party open, so the heroes are in it again.
# Nothing can prevent that, so the page says what it can't know and keeps the way back, and going back and leaving once more puts it right
async def drifted():
    c='drift'; b=await browser_page('bob'); await room(c,TWO,b); g=asyncio.Event(); st.fault('bob','set','gate',till=g); await b.evaluate("()=>{const t=window.__t=setTimeout;window.setTimeout=(f,ms,...k)=>t(f,ms===6000?700:ms,...k)}")# a write is given six seconds
    await b.click('#addb'); await until(lambda:st.writing.get(('bob','g/'+c)),'the write is not on its way'); await b.evaluate("()=>{window.setTimeout=window.__t}"); t=time.time(); await b.click('#leave'); await home(b); assert time.time()-t<5,'leaving must not wait for the write'
    await toast(b,'You left, but your heroes may still be in party DRIFT.'); assert names(c)==['Brann'] and await backs(b)==['Go back to DRIFT'],'the leave itself was saved'
    g.set(); await until(lambda:len(names(c))==3,'the late write lands'); await asyncio.sleep(.3); assert await backs(b)==['Go back to DRIFT']; await quiet_soon(b)
    await b.click('#mine button'); await until(lambda:b.locator('#lobby').is_visible(),'the party opens'); await converged(c,b); await b.click('#leave'); await home(b); await quiet(b); assert names(c)==['Brann'] and await backs(b)==[]; assert st.overlap==[('bob','g/'+c)]*2,'the second try and the leave, while the first write had no answer'; st.overlap.clear(); await b.context.close()
    # Two writes that got an error for an answer, though both are in the store. Each has had its answer and the page has read the store since, so leaving is as plain as ever
    c='drif2'; b=await browser_page('bob'); await room(c,[TWO[0]],b); st.fault('bob','set','lost',times=2)
    for k in(2,3): await b.click('#addb'); await until(lambda:len(names(c))==k,'the write lands'); await idle(b); await converged(c,b)
    await b.evaluate("()=>{document.querySelector('#toast').hidden=true}"); await b.click('#leave'); await home(b); await quiet(b); assert names(c)==['Brann'] and await backs(b)==[],'both writes were seen in the store'; await b.context.close()
    # A write that never gets an answer counts as on its way for two minutes. After that, leaving is plain again
    c='drif3'; b=await browser_page('bob'); await room(c,[TWO[0]],b); st.fault('bob','set','gate',till=asyncio.Event()); await b.click('#addb'); await until(lambda:st.writing.get(('bob','g/'+c)),'the write is not on its way')
    await b.evaluate("()=>window.__skip(120500)"); await toast(b,'The connection dropped while saving'); await idle(b); await b.evaluate("()=>{document.querySelector('#toast').hidden=true}")
    await b.click('#leave'); await home(b); await quiet(b); assert names(c)==['Brann'] and await backs(b)==[],'after two minutes the write no longer counts'; st.overlap.clear(); await b.context.close()
# The lists on the first screen change under the pointer and the focus
async def lists():
    a,c=await browser_page('ann'),await browser_page('cat'); await room('list1',TWO,a,created=int(time.time()*1000)); await c.goto(URL); join_=c.locator('#open button'); await until(join_.count,'the list'); txt=lambda x:until(lambda:c.evaluate("x=>document.querySelector('#open').textContent.includes(x)",x),x); at=lambda:c.evaluate("()=>{const a=document.activeElement;return a.closest('.orow')?a.closest('.orow').textContent.slice(0,5)+a.textContent:a.id}")
    async def add(n): await a.click('#addb'); await until(lambda:len(D('list1')['heroes'])==n,'added'); await idle(a); await txt(f'{n} of 6 heroes')
    await join_.scroll_into_view_if_needed(); r=await join_.bounding_box(); await c.mouse.move(r['x']+20,r['y']+20); await c.mouse.down(); await add(3); await c.mouse.up(); await until(lambda:c.locator('#lobby').is_visible(),'a click on Join must count when the row changes halfway'); await c.click('#leave'); await home(c); await until(join_.count,'the list')
    await c.keyboard.press('Tab'); await join_.focus(); await asyncio.sleep(.4); await add(4); assert await at()=='LIST1Join','the focus must stay'; st.put('g/list2',dict(D('list1'),created=D('list1')['created']+1)); await txt('LIST2'); assert await at()=='LIST1Join' and await c.locator('#open b').all_text_contents()==['LIST2','LIST1']
    st.put('g/list1',dict(D('list1'),phase='play')); await until(lambda:_is(join_.count(),1),'the run has begun'); assert await at()=='solo'; await c.context.close(); await a.context.close()
    # "Your parties", while another tab of the same player is in one of them
    b=await browser_page('bob'); d=await second(b,'bob'); await room('mine1',TWO,b); await room('mine2',TWO,b); await d.goto(URL); both=lambda *x:until(lambda:_is(backs(d),['Go back to '+y for y in x]),x); await both('MINE2','MINE1'); now=lambda:d.evaluate("()=>document.activeElement.textContent"); await d.bring_to_front(); await d.keyboard.press('Tab'); await d.focus('#mine .orow:nth-child(2) button'); await d.evaluate("()=>{window.n=0;new MutationObserver(m=>n+=m.length).observe(document.querySelector('#mine'),{childList:true,subtree:true})}")
    old=await d.evaluate("()=>localStorage.getItem('hexdelve-parties')"); await b.evaluate("()=>T.act({t:'add',cls:'mage',name:''}).then(()=>T.act({t:'rm',id:T.S().heroes[2].id}))"); await until(lambda:d.evaluate("x=>localStorage.getItem('hexdelve-parties')!==x",old),'saved'); await asyncio.sleep(.3); assert await now()=='Go back to MINE1','the focus must stay'
    await d.evaluate("()=>{n=0}"); await b.evaluate("()=>localStorage.setItem('hexdelve-parties',localStorage.getItem('hexdelve-parties')+' ')"); await asyncio.sleep(.2); assert await d.evaluate('n')==0,'nothing new, nothing redrawn'
    await join('mine1',b); await both('MINE1','MINE2'); assert await now()=='Go back to MINE1','the button has moved, with the focus'; await b.evaluate("()=>T.act({t:'leave'})"); await both('MINE2'); assert await d.evaluate("()=>document.activeElement.id")=='solo'; await b.context.close()
# A double click in the party room counts once, also when the first click is saved before the second comes. Keys are as fast as they like
async def twofold():
    a=await browser_page('ann'); R=[['knight','A1','ann'],['mage','A2','ann'],['rogue','B1','bob']]; n=lambda:a.locator('.hc').count()
    async def fast(q): await a.evaluate("async q=>{const c=()=>document.querySelector(q).dispatchEvent(new MouseEvent('click',{detail:1,bubbles:true,cancelable:true}));c();while(T.busy())await new Promise(r=>setTimeout(r,5));c()}",q); await idle(a)
    async def keys():
        await a.focus('#hname')
        for x in('K1','K2'): await a.keyboard.type(x); await a.keyboard.press('Enter'); await until(lambda:a.evaluate("x=>!T.busy()&&T.S().heroes.some(h=>h.name===x)&&!document.querySelector('#hname').value",x),x+', typed quickly')
    await a.goto(URL+'#solo'); await a.click('#addb',click_count=2); assert await n()==1,'one hero for a double click'; await asyncio.sleep(.45); await a.click('#addb'); await keys(); assert await n()==4; await a.locator('.hc .x').first.dblclick(); assert await n()==3,'one hero less for a double click'
    # two quick taps far from each other are two taps
    await asyncio.sleep(.45); await a.evaluate("()=>{for(const y of[300,120])[...document.querySelectorAll('.hc .x')].pop().dispatchEvent(new PointerEvent('click',{detail:1,clientX:300,clientY:y,pointerType:'touch',bubbles:true,cancelable:true}))}"); assert await n()==1,'both taps count'
    for _ in'ab': await asyncio.sleep(.45); await a.click('#addb')
    assert await n()==3
    for _ in'ab': await a.locator('.hc .x').first.focus(); await a.keyboard.press('Enter')
    assert await n()==1,'keys are not held back'
    await asyncio.sleep(.45); await room('twof1',R,a); await fast('.hc .x'); assert names('twof1')==['A2','B1']; await fast('#addb'); assert len(names('twof1'))==3; await keys(); d=await converged('twof1',a); assert names('twof1')[3:]==['K1','K2']
    # two heroes with one id: the one that was clicked goes, and nobody else's is asked about
    s=await room('twof2',R,a); s['heroes'][2]['id']=s['heroes'][0]['id']; s['rev']+=1; st.put('g/twof2',s); seen=lambda:until(lambda:a.evaluate("r=>T.S().rev===r",D('twof2')['rev']),'the new state'); await seen(); x=a.locator('.hc',has_text='B1').locator('.x'); await asyncio.sleep(.45); await x.focus(); await a.keyboard.press('Enter'); assert await a.locator('.hc.ask').all_text_contents()==['B1Tap × again to remove×'] and await x.evaluate("e=>e===document.activeElement"); await asyncio.sleep(.45); await a.keyboard.press('Enter'); await until(lambda:len(names('twof2'))==2,'removed'); assert names('twof2')==['A1','A2'],'the wrong hero was removed'
    # an action from an older page names no player
    s=dict(s,rev=D('twof2')['rev']+1,f=D('twof2')['f']); st.put('g/twof2',s); await seen(); await a.evaluate("id=>T.act({t:'rm',id})",s['heroes'][0]['id']); assert names('twof2')==['A2','B1']; assert not await a.evaluate("id=>T.act({t:'rm',id,o:'zed'})",s['heroes'][1]['id']); await a.context.close()
# Taken out, and the line that says so is gone from the log by the time the player is back
async def faded():
    b=await browser_page('bob'); GONE='Your heroes are no longer in this party.'; list_=lambda:b.evaluate("()=>JSON.parse(localStorage.getItem('hexdelve-parties')||'[]').map(p=>p.c)")
    async def ann(c,js): st.put('g/'+c,await node("const S=%s,out=()=>L.apply(S,'ann',{t:'rm',id:S.heroes.find(h=>h.owner==='bob').id}),go=()=>L.apply(S,'ann',{t:'start'}),talk=()=>{for(let i=0;i<45;i++)S.log.push({t:'x'+i,k:''});S.log=S.log.slice(-40)};%s;S.rev++;S.did=['zz'];S.fx=[];console.log(JSON.stringify(S))"%(json.dumps(D(c)),js)))
    async def visit(c,js): await room(c,TWO,b); await b.evaluate("()=>{location.hash=''}"); await home(b); await ann(c,js); await join(c,b); await until(lambda:_without(c),'the list is put right')
    async def _without(c): return c not in await list_()
    hint=lambda:b.text_content('#hint'); lout=b.locator('#lout')
    await visit('fade1','out();go();talk()'); t=await hint(); assert t.startswith(GONE+' You’re watching'),t; assert GONE in await b.evaluate("()=>new Promise(r=>setTimeout(()=>r(document.querySelector('#saylog').textContent),200))")
    # told once, and not at all to a player who comes back to the run later
    await b.reload(); await until(lambda:b.locator('#game').is_visible(),'again'); await converged('fade1',b); assert GONE not in await hint()
    # a whole run went by, and the party is back in its room. A new hero ends the matter
    await visit('fade2',"out();go();S.phase='lost';L.apply(S,'ann',{t:'lobby'})"); assert await lout.text_content()==GONE+' You can add heroes again.' and await lout.is_visible(); await b.click('#addb'); await until(lambda:len(names('fade2'))==2,'added'); await idle(b); assert await lout.is_hidden()
    # a whole run went by and the next has begun, so the log is short and the line is gone all the same
    await visit('fade7',"out();go();S.phase='lost';L.apply(S,'ann',{t:'lobby'});go()"); assert len(D('fade7')['log'])<20 and (await hint()).startswith(GONE)
    # the player wanted to leave, but the heroes stayed, as they were told. Taken out after that is no leaving
    await room('fade8',TWO,b,seed=5); st.fault('bob','set','throw',code='quota_exceeded'); await b.click('#leave'); await home(b); assert 'are still in party FADE8' in await b.text_content('#toast'); await ann('fade8','out();go();talk()'); await join('fade8',b); await until(lambda:_without('fade8'),'the list is put right'); assert (await hint()).startswith(GONE)
    # the page was open but asleep meanwhile
    await room('fade3',TWO,b); await ann('fade3','out();go();talk()'); await converged('fade3',b); assert (await hint()).startswith(GONE)
    # the line is still there, or the player left by themselves, in a room where a run was before: in one of two tabs, or with a page closed too early to see it through
    await visit('fade4','out();go()'); assert GONE not in await hint() and 'taken out of the party' in await hint()
    await room('fade5',TWO,b,seed=5); d=await second(b,'bob'); await join('fade5',d); await b.locator('.hc .x').click(); await until(lambda:names('fade5')==['Brann'],'removed'); await converged('fade5',b,d); assert await d.locator('#lout').is_hidden() and await lout.is_hidden() and 'fade5' not in await list_()
    await room('fade6',TWO,b,seed=5); st.fault('bob','set','slow',wait=.5); await b.click('#leave'); await until(lambda:st.writing.get(('bob','g/fade6')),'the write is sent'); b=await anew(b); lout=b.locator('#lout'); await until(lambda:names('fade6')==['Brann'],'left'); await b.goto(URL); await b.click('#mine .orow:has-text("FADE6") button'); await until(lambda:b.locator('#lobby').is_visible(),'open'); await converged('fade6',b); assert await lout.is_hidden() and 'fade6' not in await list_()
    await b.context.close()

# Somebody with no hero in the party: Start is not theirs to press, and at the end of a run their way leads home, not to the party room
async def stranger():
    a,c=await browser_page('ann'),await browser_page('cat'); await room('strng',TWO,a,c)
    assert await a.locator('#startb').is_enabled() and await c.locator('#startb').is_disabled(),'only a player with a hero starts the run'; t=await c.text_content('#lnote'); assert t.endswith('Anyone with a hero in the party can start the run.'),t
    st.put('g/strng',dict(await fight('strng',TWO),phase='won',rev=50)); await until(lambda:c.locator('#over').is_visible(),'the end screen'); await until(lambda:a.locator('#over').is_visible(),'the end screen')
    assert await c.text_content('#ovb')=='Back to start' and await a.text_content('#ovb')=='Back to the party room'; r=D('strng')['rev']; await c.click('#ovb'); await home(c); await asyncio.sleep(.3); assert D('strng')['rev']==r and D('strng')['phase']=='won','a visitor sends nobody back'
    for p in(a,c): await p.context.close()
# A party document whose code field names another party. The page shows and copies the code it was opened with, which is where the others find it
async def wrongcode():
    a=await browser_page('ann'); s=await node("const S=L.newState('wrong','ann');L.apply(S,'ann',{t:'add',cls:'knight'});console.log(JSON.stringify(S))"); st.put('g/right',s); await a.goto(URL+'#party-right'); await until(lambda:a.locator('#lobby').is_visible(),'the party room')
    assert await a.text_content('#lcode')=='RIGHT' and await a.text_content('#where')=='Party RIGHT'
    await a.click('#copyc'); await until(lambda:a.locator('#toast').is_visible(),'copied'); t=await a.text_content('#toast'); clip=await a.evaluate("()=>navigator.clipboard?navigator.clipboard.readText().catch(()=>''):''"); assert 'WRONG' not in t and ('The code is RIGHT' in t or clip=='RIGHT'),(t,clip)
    st.put('g/right',dict(await fight('wrong',TWO),rev=20)); await until(lambda:a.locator('#game').is_visible(),'the run'); g=await a.text_content('#gcode'); assert g.startswith('Code RIGHT') and await a.text_content('#where')=='Party RIGHT',g; await a.context.close()
# Open parties whose heroes are no list, or too many: left out, so no row says "undefined of 6" or "9 of 6"
async def oddlist():
    c=await browser_page('cat'); now=int(time.time()*1000); s=await node("const S=L.newState('oddok','ann');for(let i=0;i<6;i++)L.apply(S,'ann',{t:'add',cls:'knight',name:'K'+i});console.log(JSON.stringify(S))"); st.put('g/oddok',s); st.put('g/odda7',dict(s,code='odda7',heroes=s['heroes']+s['heroes'][:3],created=now+9))
    for k,h in(('odda1',5),('odda2','<b>xx</b>'),('odda3',{'length':99}),('odda4',[1]*40),('odda5',None)): st.put('g/'+k,{'phase':'lobby','created':now+5,'heroes':h,'code':k})
    await c.goto(URL); await until(lambda:c.evaluate("()=>document.querySelector('#open').textContent.includes('ODDOK')"),'the list'); await asyncio.sleep(.3); t=await c.evaluate("()=>[...document.querySelectorAll('#open .orow')].map(r=>r.textContent)")
    assert len(t)==1 and t[0].startswith('ODDOK6 of 6 heroes'),t; await c.context.close()

# ---------------- actions that arrive after the party has moved on: they are refused and the player is told, also with two tabs that show the same level-up choice
async def watch_toasts(*pgs):
    for pg in pgs: await pg.evaluate("()=>{window.__toasts=[];const t=document.querySelector('#toast');new MutationObserver(()=>{if(!t.hidden)window.__toasts.push(t.textContent)}).observe(t,{childList:true,subtree:true,characterData:true,attributes:true})}")
async def moved_on(pg): return any('The party has moved on' in t for t in await pg.evaluate("()=>window.__toasts||[]"))
async def restage(c,js): s=await node("const S=%s,m=L.mapOf(S),near=(x,y)=>L.cellsWithin(x,y,1).filter(([a,b])=>m.t[I(a,b)]&&L.hd(a,b,x,y)===1),put=(u,[x,y])=>{u.x=x;u.y=y};S.rev++;S.fx=[];%s;console.log(JSON.stringify(S))"%(json.dumps(D(c)),js)); st.put('g/'+c,s); return s
async def stale_end():
    a,b=[await browser_page(w) for w in('ann','bob')]; c='stend'; await party(c,a,b); await watch_toasts(a)
    # ann presses End turn in round 1 of the fight on floor 1. Her phone sleeps as the read comes back
    await a.evaluate("()=>window.__sleep('get')"); await a.evaluate("()=>{T.act({t:'end',r:T.S().round})}"); await until(lambda:a.evaluate("()=>window.__asleep()"),'ann’s phone never fell asleep'); await asyncio.sleep(4.5)
    # meanwhile the fight was won, floor 2 reached and a new fight begun there, round 1 again
    await restage(c,"S.foes=[];S.mode='explore';S.ready={};S.floor=2;L.populate(S);S.traps=[];S.vault=S.haven=-1;const M=L.mapOf(S),cs=M.rooms[0].cells;S.heroes.forEach((h,i)=>{h.lvl=2;h.pick=[];h.due=0;h.ap=2;h.mp=h.mv;h.cd={};h.st={};[h.x,h.y]=cs[i]});const f=S.foes.find(f=>f.kind!=='warden');f.awake=true;S.foes=[f];S.mode='combat';S.round=1;S.seen='1'.repeat(W*H);S.did=[...S.did,'bobmove'];S.f+=3")
    await a.evaluate("()=>window.__wake()"); await idle(a); d=await converged(c,a,b)
    assert d['floor']==2 and d['round']==1 and d['ready']=={},f'the End turn of floor 1 counted on floor 2: {d["ready"]}'; await until(lambda:moved_on(a),'ann is not told'); await a.context.close(); await b.context.close()
async def stale_move():
    a,b=[await browser_page(w) for w in('ann','bob')]; c='stmov'; await party(c,a,b); await watch_toasts(a)
    await restage(c,"S.foes=[];S.mode='explore';S.ready={}"); await converged(c,a,b); x=await stepcell(a,0)
    await a.evaluate("()=>window.__sleep('get')"); await cell(a,*x); await until(lambda:a.evaluate("()=>window.__asleep()"),'ann’s phone never fell asleep'); await asyncio.sleep(4.5)
    # floor 2, reached by bob meanwhile. The hex ann clicked is floor there too, next to where her hero now stands
    s=await restage(c,"S.floor=2;L.populate(S);S.foes=[];S.mode='explore';S.traps=[];S.vault=S.haven=-1;const M=L.mapOf(S),X=%s,open=i=>M.t[i]&&!(i%%W===X[0]&&(i/W|0)===X[1]);let k=-1;for(let i=0;i<W*H&&k<0;i++)if(open(i)&&L.hd(i%%W,i/W|0,X[0],X[1])===1)k=i;S.seen='1'.repeat(W*H);const h=S.heroes[0];h.x=k%%W;h.y=k/W|0;const free=[];for(let i=0;i<W*H;i++)if(open(i)&&i!==k)free.push(i);S.heroes[1].x=free[50]%%W;S.heroes[1].y=free[50]/W|0;S.f+=3;S.did=[...S.did,'bobstairs']"%json.dumps(x))
    assert await node("const S=%s,h=S.heroes[0];console.log(JSON.stringify(L.apply(S,'ann',{t:'move',h:h.id,x:%d,y:%d})))"%(json.dumps(s),x[0],x[1])),'the click must be a legal step on floor 2 as well'
    h0=[s['heroes'][0]['x'],s['heroes'][0]['y']]; await a.evaluate("()=>window.__wake()"); await idle(a); d=await converged(c,a,b)
    assert d['floor']==2 and [d['heroes'][0]['x'],d['heroes'][0]['y']]==h0,'a step clicked on floor 1 was taken on floor 2'; await until(lambda:moved_on(a),'ann is not told'); await a.context.close(); await b.context.close()
async def stale_end2():
    a,b=[await browser_page(w) for w in('ann','bob')]; c='sten2'; s=await party(c,a,b); fc=s['fc']; await watch_toasts(a)
    st.fault('ann','acquire','slow',wait=1.5); await a.evaluate("()=>{T.act({t:'end',r:T.S().round})}"); await asyncio.sleep(.2)
    # while ann's End turn is on its way, bob's last blow ends the fight and his next step wakes the next room: round 1 again, on the same floor
    await restage(c,"S.foes=[];S.mode='explore';S.round=0;S.ready={};S.did=[...S.did,'b1'];S.f+=1"); await asyncio.sleep(.3)
    await restage(c,"const r=m.rooms[1];S.foes=[{id:'g2',kind:'goblin',x:r.x,y:r.y,hp:30,mhp:30,dmg:1,arm:0,awake:false,g:2,st:{}}];L.wake(S,new Set([I(r.x,r.y)]));S.did=[...S.did,'b2'];S.f+=1")
    await idle(a); d=await converged(c,a,b)
    assert d['mode']=='combat' and d['round']==1 and d['fc']==fc+1 and d['ready']=={},f'the End turn of the last fight counted in the next: {d["ready"]}'; await until(lambda:moved_on(a),'ann is not told')
    assert await a.locator('[data-fk=end]').count()>0,'ann can still end her turn in the new fight'; await a.context.close(); await b.context.close()
async def tabs_pick():
    a,b=[await browser_page(w) for w in('ann','bob')]; c='tpick'; await party(c,a,b); a2=await second(a,'ann, tab 2'); await join(c,a2)
    # a choice whose next roll offers the same upgrade again, so a second press would take it twice
    s=await restage(c,"S.foes=[];S.mode='explore';S.ready={};S.seen='1'.repeat(W*H);const h=S.heroes[0];h.lvl=3;h.due=1;let u=null;for(let n=0;n<40&&!u;n++){h.pick=L.rollUps(L.rng(n),h);u=h.pick.find(u=>{const T=JSON.parse(JSON.stringify(S));L.apply(T,'ann',{t:'pick',h:h.id,id:u});return T.heroes[0].pick.includes(u)})}S.u=u")
    u=s.pop('u'); assert u,'no such choice'; st.put('g/'+c,s); await converged(c,a,a2,b)
    await a.reload(); await until(lambda:a.evaluate("()=>!!window.T&&!!T.S()"),'tab 1 never came back'); await a.evaluate("()=>{for(let i=0;i<500;i++)Math.random()}"); await converged(c,a,a2,b); await watch_toasts(a,a2)
    for p in(a,a2):
        if await p.locator('#lvl').is_hidden(): await p.click('[data-fk=lvl]')
        await p.wait_for_selector(f'[data-fk=up{u}]')
    await asyncio.sleep(.6); st.fault('ann, tab 2','acquire','slow',wait=1.5)# tab 2 reads after tab 1 has saved
    await a2.click(f'[data-fk=up{u}]'); await a.click(f'[data-fk=up{u}]'); await asyncio.gather(idle(a),idle(a2)); d=await converged(c,a,a2,b); h=d['heroes'][0]
    assert h['up']==[u] and h['due']==0 and len(h['pick'])==3,f'one press, one upgrade: {h["up"]} {h["pick"]}'; await until(lambda:moved_on(a2),'tab 2 is not told'); assert not await moved_on(a)
    await a.context.close(); await b.context.close()
CASES={'flow':flow,'together':together,'leases':leases,'turns':turns,'blame':blame,'seen twice':seenfx,'late write':lambda:late(False),'late write, writer gone':lambda:late(True),'two late writes':late2,'late write, listener behind':lambda:late3(False),'late write, listener anew':lambda:late3(True),'late write, second try unsure':lambda:late5('lost'),'late write, second try unanswered':lambda:late5('mute'),'late write, second try slow':lambda:late5('slow'),'late write, a mate built on it':lambda:late5('mate'),'late write, a mate built on what was heard':lambda:late5('mate2'),'calm link':calm,'own write, listener behind':behind,'listener throws':thrower,'errors':errors,'silence':silence,'mute':mute,'offline':offline,'access':access,'waiting':waiting,'two tabs':tabs,'asleep':asleep,'patience':patience,'leaving':goodbye,'taken out':taken,'confirmed':confirmed,'way back':wayback,'in doubt':doubted,'adrift':drifted,'lists':lists,'double click':twofold,'line gone':faded,'stranger':stranger,'wrong code':wrongcode,'odd list':oddlist,'stale end':stale_end,'stale move':stale_move,'stale end, next fight':stale_end2,'two tabs pick':tabs_pick}
async def main():
    global B; t0=time.time(); pick=sys.argv[1:] or list(CASES); bad=[]; gate=asyncio.Semaphore(3)
    async def one(n):
        async with gate:
            t=time.time(); NOW.set(Store()); stores.append(NOW.get())
            try: await CASES[n](); print(f'ok  {n} ({time.time()-t:.0f} s)',flush=True)
            except Exception as e: bad.append(n); print(f'FAIL {n}: {type(e).__name__} {str(e)[:700]}',flush=True); import traceback; print(''.join(traceback.format_tb(e.__traceback__)[-2:])[:900])
    async with async_playwright() as p:
        B=await p.chromium.launch(); await asyncio.gather(*[one(n) for n in pick]); await B.close()
    assert not errs,'page errors: '+'; '.join(dict.fromkeys(errs)); over=[o for s in stores for o in s.overlap]; assert not over,f'two writes at once from one page: {over}'
    if bad: sys.exit('FAIL: '+', '.join(bad))
    print(f'PASS: {len(pick)} online cases, {time.time()-t0:.0f} s')
asyncio.run(main())

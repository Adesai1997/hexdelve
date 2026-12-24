# Shared by the co-op harnesses here: a mock of the artifact's db store, the page's side of it, and a World of players in one browser.
# The Store and the SHIM were copied from tests/online.py as it stood on 2026-12-22 (commit 4fd9bc5), never imported: importing that file runs it.
# When tests/online.py changes what its mock allows, bring the change over by hand. On top of the copy: latency profiles, random faults, late writes in bursts,
# a write history (writes, raw, lands), flying (slow writes still on their way), mute, ack, a toast recorder, a sleep that starts at once, and fresh random numbers on each load.
# The page: PAGE in the environment, else index.html of the repo. Output: OUT in the environment, else out/ next to this file. SHORTEN=0: renewing a lease never shortens it
import asyncio, json, os, pathlib, random, re, subprocess, time
from playwright.async_api import async_playwright, Error as PWError
HERE=pathlib.Path(__file__).resolve().parent; REPO=HERE.parents[2]; URL='http://hexdelve.test/'; SHORTEN=os.environ.get('SHORTEN','1')=='1'
NAMES=json.loads((HERE/'names.json').read_text())  # what the page hands out to the bot; stage.js reads the same list
BOT=(REPO/'tests'/'bot.js').read_text()
def outfile(name=''):
    """Where harnesses write: OUT, else out/ next to this file"""
    d=pathlib.Path(os.environ.get('OUT') or HERE/'out'); d.mkdir(parents=True,exist_ok=True); return d/name if name else d
def page_src(spec='new'):
    """'new': PAGE, else the repo's index.html. A file: that file. Anything else is a git revision, read with git show and never stored"""
    if spec in('','new'): return pathlib.Path(os.environ.get('PAGE') or REPO/'index.html').read_text(encoding='utf-8')
    if pathlib.Path(spec).is_file(): return pathlib.Path(spec).read_text(encoding='utf-8')
    r=subprocess.run(['git','-C',str(REPO),'show',spec+':index.html'],capture_output=True)
    if r.returncode: raise SystemExit(f'no page for {spec!r}: not a file and not a git revision')
    return r.stdout.decode('utf-8')
def make_html(spec='new'):
    """The page with a probe line (the game script sits in a {} block, so nothing else reaches S) and the repo's bot inside"""
    h=page_src(spec)
    hook="window.T={S:()=>S,busy:()=>!!busy,act,me:()=>me,lastDid:()=>lastDid,doubt:()=>doubt,sure:()=>sure,dbg:()=>({back:back&&[back.rev,back.f,back.did[back.did.length-1]],backT:!!backT,busy:!!busy,sure,doubt,hold,net:{...net},leaving:!!leaving,code,S:S&&[S.rev,S.f,S.did[S.did.length-1],S.phase],hidden:document.hidden,now:Math.round(performance.now())}),L:{"+','.join(f"{n}:typeof {n}!=='undefined'?{n}:undefined" for n in NAMES)+"}};\nwindow.BOT=(()=>{const module={exports:{}},process={env:{LAPSE:'0.1'}};"+BOT+";return module.exports(window.T.L)})();\n"
    mark='const id=uidStr(),from=S,st=stateRef;'
    if '// ===== start:' not in h or mark not in h: raise SystemExit(f'the page {spec!r} lacks the line the harness hangs on (mark in lib.py): too old a revision, or act() has changed')
    at=h.index('// ===== start:'); h=h[:at]+hook+h[at:]
    return h.replace(mark,mark+'window.__lastId=id;')  # the only change besides the hook: tells the harness the id of each action
def tag(spec): return re.sub(r'[^\w.-]+','_',spec)  # a page spec as part of a file name
class DbError(Exception):
    def __init__(s,code): super().__init__(code); s.code=code
PROFILES={'fast':(.005,.025),'mid':(.05,.2),'slow':(.3,.75)}
class Store:
    """Documents, leases and listeners. Every reply takes a while. Faults: set per client with fault(), or by chance (fault share p, late writes late and burst)"""
    def __init__(s,profile='fast',fault=0.0,seed=1):
        s.docs={}; s.vers={}; s.leases={}; s.subs=[]; s.faults=[]; s.calls=[]; s.down=set(); s.ro=set(); s.overlap=[]; s.writing={}; s.cache={}; s.log=[]; s.open={}
        s.lo,s.hi=PROFILES[profile]; s.p=fault; s.r=random.Random(seed); s.writes=[]; s.nf={}; s.quiet=False; s.mute=s.deaf=set(); s.flying=0; s.burst=0; s.left=0; s.lands=[]
    # mute, deaf (the name in tests/online.py): clients whose listeners are handed nothing for now, while their calls go through. quiet: no faults by chance, for a settle check
    def lag(s): return s.r.uniform(s.lo,s.hi)
    # op: acquire, get or set. kind: throw (code), slow (wait, then do it), gate (wait for the event ev or till, then do it), hang (never answers), lost (done, but the reply is an error),
    # held or ack (done, but the reply waits for the event), stale (get: an unconfirmed copy). Every fault that ran carries ran, the time it did
    def fault(s,who,op,kind,times=1,**k): s.faults.append(dict(who=who,op=op,kind=kind,times=times,**k))
    def take(s,who,op):
        for f in s.faults:
            if f['who']==who and f['op']==op and f['times']>0: f['times']-=1; return f
        if op=='set' and getattr(s,'late',0) and not s.quiet and (s.left>0 or s.r.random()<s.late):
            # a burst: the next few writes of anyone are late too, and all of them land within about a second of each other
            if s.left>0: s.left-=1
            else: s.left=s.r.randint(0,s.burst) if s.burst else 0; s.at=time.time()+s.r.uniform(4.2,7)
            s.nf['set late']=s.nf.get('set late',0)+1; return dict(kind='slow',late=True,wait=max(4.1,s.at-time.time()+s.r.uniform(0,1.2)))
        if s.p and not s.quiet and s.r.random()<s.p:
            x=s.r.random()
            if x<.35: f=dict(kind='throw')
            elif x<.55: f=dict(kind='lost')
            elif x<.70 and op=='get': f=dict(kind='stale')
            elif x<.93: f=dict(kind='slow',wait=s.r.uniform(.3,3.5) if s.r.random()<.8 else s.r.uniform(4,9))
            else: f=dict(kind='hang')
            s.nf[op+' '+f['kind']]=s.nf.get(op+' '+f['kind'],0)+1; return f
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
            if f.get('kind')=='gate': await f['ev' if 'ev' in f else 'till'].wait()
            if f.get('kind')=='throw': raise DbError(f.get('code','unavailable'))
            if f.get('kind')=='slow' and op=='set':
                s.flying+=1
                try: await asyncio.sleep(f['wait'])
                finally: s.flying-=1
            elif f.get('kind')=='slow': await asyncio.sleep(f['wait'])
            out=s.run(who,op,path,arg); f['ran']=time.time()
            if f.get('late'): s.lands.append((time.time(),who))
            if f.get('kind') in('held','ack'): await f['ev' if 'ev' in f else 'till'].wait()
            if f.get('kind')=='lost': raise DbError('unavailable')
            if f.get('kind')=='stale': out['fromCache']=True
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
        else:
            s.docs[path]=json.loads(raw); s.log.append((who,'set',data.get('rev'),data.get('f'))); s.raw=getattr(s,'raw',[])+[(who,raw)]
            if path.startswith('g/'): s.writes.append(dict(t=time.time(),who=who,path=path,rev=data.get('rev'),f=data.get('f'),did=list(data.get('did') or []),phase=data.get('phase'),round=data.get('round'),fc=data.get('fc'),mode=data.get('mode'),n=len(data.get('heroes') or []),size=len(raw),created=data.get('created'),seed=data.get('seed'),floor=data.get('floor')))
        for x in list(s.subs):
            if x['path']==path or x['path']==path.split('/')[0]: s.send(x)
    def answer(s,x):
        if '/' in x['path']: return s.snap(x['path'])
        q=x['q']; ds=[(k,v) for k,v in sorted(s.docs.items()) if k.startswith(x['path']+'/') and all(v.get(f)==val for f,_,val in q['where'])]
        if q['order']: ds.sort(key=lambda d:d[1].get(q['order'][0]) or 0,reverse=q['order'][1]=='desc')
        return {'docs':[s.snap(k) for k,_ in ds[:q['limit']]]}
    def send(s,x,snap=None,wait=None): x['q_'].put_nowait((time.time()+(s.lag() if wait is None else wait),snap))
    async def pump(s,x):
        try:
            while True:
                due,snap=await x['q_'].get(); await asyncio.sleep(max(0,due-time.time()))
                while x['who'] in s.down or x['who'] in s.mute or x['who'] in s.deaf: await asyncio.sleep(.02)
                v=snap or s.answer(x); await x['page'].evaluate("([i,v])=>window.__deliver&&window.__deliver(i,v)",[x['id'],v]); x['got']=v
        except PWError as e:
            s.subs=[y for y in s.subs if y is not x]
            if not(x['page'].is_closed() or any(k in str(e) for k in('closed','destroyed','navigat','detached'))): s.pumperr=getattr(s,'pumperr',[])+[(x['who'],str(e)[:500])]; print('PUMP ERROR',x['who'],str(e)[:800],flush=True)
    def sub(s,page,who,id,path,q):
        if q: assert path.count('/')%2==0 and len(q['where'])<=10 and all(op=='==' for _,op,_ in q['where']) and 1<=q['limit']<=1000,q
        if sum(x['page']==page for x in s.subs)>=64: return asyncio.ensure_future(page.evaluate("([i,c])=>window.__fail(i,c)",[id,'resource_exhausted']))
        x=dict(page=page,who=who,id=id,path=path,q=q,q_=asyncio.Queue()); s.subs.append(x); c=s.cache.get((who,path))
        if c: s.send(x,dict(c,fromCache=True),0)
        s.send(x); x['task']=asyncio.ensure_future(s.pump(x))
    def unsub(s,page,id):
        for x in list(s.subs):
            if x['page']==page and x['id']==id: s.subs.remove(x); x['task'].cancel()
    async def end(s,who,code):
        for x in list(s.subs):
            if x['who']==who and '/' in x['path']:
                s.subs.remove(x); x['task'].cancel()
                try: await x['page'].evaluate("([i,c])=>window.__fail(i,c)",[x['id'],code])
                except PWError: pass
SHIM="""(()=>{window.__said=[];window.__toasts=[];window.__rej=[];window.addEventListener('unhandledrejection',e=>{window.__rej.push(String(e.reason&&(e.reason.stack||e.reason.code||e.reason)))});
document.addEventListener('DOMContentLoaded',()=>{document.querySelectorAll('.net').forEach((e,i)=>i||new MutationObserver(()=>window.__said.push(e.textContent)).observe(e,{childList:true,characterData:true,subtree:true}));
 const t=document.querySelector('#toast');if(t)new MutationObserver(()=>{if(!t.hidden&&t.textContent){window.__toasts.push(t.textContent);if(window.__toast)window.__toast(t.textContent)}}).observe(t,{childList:true,characterData:true,subtree:true,attributes:true})});
const CFG=__CFG__,jump=+(sessionStorage.jump||0);let skew=jump;const pn=performance.now.bind(performance),dn=Date.now;performance.now=()=>pn()+skew;Date.now=()=>dn()+skew;window.__skip=ms=>{skew+=ms};
let nap=null,held=[],sleepAfter='';const later=window.setTimeout.bind(window);window.setTimeout=(f,ms,...a)=>later(function go(){if(nap!==null)held.push(()=>later(go,400));else f(...a)},ms);
const awake=()=>nap===null?0:new Promise(ok=>held.unshift(ok));window.__sleep=op=>{sleepAfter=op};window.__sleepnow=()=>{nap=pn()};window.__asleep=()=>nap!==null;window.__wake=(extra)=>{const gap=pn()-nap;nap=null;skew-=gap;const dw=Date.now,g=gap+(extra||0);Date.now=()=>dw()+g;held.splice(0).forEach((f,i)=>later(f,i*5))};
let tabs=1,loads=1;try{tabs=+(sessionStorage.tab||(sessionStorage.tab=localStorage.tab=+(localStorage.tab||0)+1));loads=sessionStorage.loads=+(sessionStorage.loads||0)+1}catch(e){}let a=CFG.seed+97*(tabs-1)+7907*(loads-1);Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const freeze=o=>{if(o&&typeof o==='object'){Object.values(o).forEach(freeze);Object.freeze(o)}return o},subs=new Map();let n=0;
const snap=(s,pend)=>{const d=freeze(s.data||undefined);return Object.freeze({id:s.id,exists:!!s.exists,data:()=>d,metadata:Object.freeze({fromCache:!!s.fromCache,hasPendingWrites:!!pend})})};
const check=(p,even)=>{if(typeof p!=='string')throw new TypeError('path must be a string');const g=p.split('/');if(!g.every(x=>/^[\\w\\-.~:@+]{1,200}$/.test(x)&&x!=='.'&&x!=='..')||(g.length%2===0)!==even)throw new TypeError('bad path '+p);return p};
const plain=(o,d)=>{if(d>32)return false;if(o===null||typeof o==='string'||typeof o==='boolean')return true;if(typeof o==='number')return Number.isFinite(o);if(typeof o!=='object')return false;const p=Object.getPrototypeOf(o);return(Array.isArray(o)||p===Object.prototype)&&Object.values(o).every(x=>plain(x,d+1))};
const call=async(op,p,x)=>{const r=await window.__call(op,p,x===undefined?null:x);if(op===sleepAfter){sleepAfter='';nap=pn()}await awake();if(r.code)throw Object.freeze({code:r.code,message:'mock'});return r.ok};
window.__deliver=(i,v)=>{try{window.__deliver0(i,v)}catch(e){window.__bad('the listener threw: '+String(e&&(e.stack&&!String(e.stack).startsWith(String(e))?String(e)+' '+e.stack:e.stack||e.code||e)).slice(0,600))}};window.__deliver0=(i,v)=>{if(nap!==null){held.push(()=>window.__deliver(i,v));return}const s=subs.get(i);if(!s)return;if(v.docs){const docs=v.docs.map(d=>snap(d));s.next(Object.freeze({docs:Object.freeze(docs),size:docs.length,empty:!docs.length,docChanges:()=>[],metadata:{fromCache:!!v.fromCache,hasPendingWrites:false}}));return}s.last=v;s.next(snap(v))};
window.__fail=(i,c)=>{const s=subs.get(i);subs.delete(i);if(s)s.error?s.error({code:c,message:'mock'}):window.__bad('listener died without a handler')};
const safe=f=>v=>{try{f(v)}catch(e){window.__bad('a listener threw: '+String(e&&(e.stack&&!String(e.stack).startsWith(String(e))?String(e)+' '+e.stack:e.stack||e.code||e)).slice(0,400))}};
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
ENGINE=os.environ.get('ENGINE','chromium')# chromium (default), firefox or webkit. Firefox has no is_mobile
class World:
    """One store, one browser, any number of players"""
    def __init__(w,B,st,html): w.B=B; w.st=st; w.html=html; w.errs=[]; w.toasts=[]
    def moves(w,pg): pg.on('request',lambda r:[w.st.unsub(pg,x['id']) for x in list(w.st.subs) if x['page']==pg] if r.is_navigation_request() else None)
    def wire(w,pg,who):
        pg.who=who; pg.set_default_timeout(30000); pg.on('pageerror',lambda e:w.errs.append(f'{who}: pageerror {e}')); pg.on('console',lambda m:w.errs.append(f'{who}: console {m.text}') if m.type=='error' and 'Failed to load resource' not in m.text else None)
    async def page(w,who,html=None,size=(1100,800),can=True,**cfg):
        st=w.st; body=html or w.html; ctx=await w.B.new_context(viewport={'width':size[0],'height':size[1]},has_touch=size[0]<500,**({} if ENGINE=='firefox' else {'is_mobile':size[0]<500})); pg=await ctx.new_page(); w.wire(pg,who)
        await ctx.route('**/*',lambda r:r.fulfill(body=body,content_type='text/html') if r.request.url.startswith(URL) else r.abort())
        bind=ctx.expose_binding; await bind('__call',lambda s,op,p,x:st.call(s['page'].who,op,p,x)); await bind('__sub',lambda s,i,p,q:st.sub(s['page'],s['page'].who,i,p,q) and None); await bind('__unsub',lambda s,i:st.unsub(s['page'],i)); await bind('__bad',lambda s,x:w.errs.append(f'{who}: {x}')); await bind('__toast',lambda s,x:w.toasts.append((time.time(),who,x)))
        ctx.on('page',lambda p:w.moves(p)); w.moves(pg)
        await ctx.add_init_script(SHIM.replace('__CFG__',json.dumps(dict(id=who,can=can,seed=sum(map(ord,who))*7919+int(st.r.random()*1e6),**cfg)))); return pg
    async def anew(w,pg):
        p=await pg.context.new_page(); w.wire(p,pg.who); await pg.close(); return p
async def until(f,what,t=15):
    e=time.time()+t
    while True:
        v=f(); v=await v if asyncio.iscoroutine(v) else v
        if v: return v
        if time.time()>e: raise AssertionError('timed out: '+(what() if callable(what) else what))
        await asyncio.sleep(.05)
def lineage(writes):
    """The ids of all actions in the history of the last write, oldest first, and the writes that are not part of that history"""
    if not writes: return [],[]
    lin=list(writes[-1]['did']); forks=[]
    for w in reversed(writes[:-1]):
        d=w['did']
        if not d:
            continue
        if d[-1] in lin:
            p=lin.index(d[-1]); k=min(len(d),p+1)
            if d[-k:]==lin[p-k+1:p+1]:
                if len(d)>p+1 and len(lin)>=1: lin=d[:len(d)-(p+1)]+lin
                continue
        forks.append(w)
    return lin,forks

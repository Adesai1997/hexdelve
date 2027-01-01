# Monkey tester for solo Hexdelve: seeded random taps, clicks, keys, scrolls, resizes, flips and reloads, with checks after every event.
# Reads the page (PAGE in the environment, else index.html of the repo), writes only to out/ next to itself (or OUT).
# Usage:  python3 monkey.py run <first session> <sessions> <events per session> <minutes> [sizes, e.g. 375x667,844x390]
#         python3 monkey.py replay <failure file> [n]        replays the recorded events n times, prints the step and the failure each time
#         python3 monkey.py reduce <failure file> [minutes]  cuts the events down, writes <failure file>.min.json
# ENGINE=firefox or ENGINE=webkit plays in Playwright's Firefox or WebKit (default chromium); output then goes to out/<engine>/. See the README
# Session k plays size k%3 (1280x860, 375x667, 844x390) from start (k//3)%9 with seed 1000+k, so a session number alone names a run. A failing session is written to out/fail-<k>.json
import hashlib, json, os, pathlib, random, re, subprocess, sys, time
from playwright.sync_api import sync_playwright
HERE=pathlib.Path(__file__).resolve().parent; REPO=HERE.parents[2]; ENGINE=os.environ.get('ENGINE','chromium')
if ENGINE not in('chromium','firefox','webkit'): sys.exit('ENGINE is chromium, firefox or webkit')
OUT=pathlib.Path(os.environ.get('OUT') or (HERE/'out' if ENGINE=='chromium' else HERE/'out'/ENGINE)); OUT.mkdir(parents=True,exist_ok=True)
# WebKit reports a harmless ResizeObserver loop on desktop resizes, which Chromium's pageerror never shows (BACKLOG 79): off Chromium it is counted, not failed
NOISE=lambda t:ENGINE!='chromium' and 'ResizeObserver loop' in t; QUIET=[0]
SRCFILE=pathlib.Path(os.environ.get('PAGE') or REPO/'index.html'); SRC=SRCFILE.read_text(encoding='utf-8')
KEY=hashlib.sha1((SRC+(HERE/'gen.js').read_text()).encode()).hexdigest()[:8]  # names the hooked copy and the prepared saves of this page, so two pages never share them
HOOK="window.T={S:()=>S,G:()=>G,sel:()=>sel,skillSel:()=>skillSel,selHero:()=>S?selHero():null,reach:()=>reach(),lit:()=>lit(),okState,loadState,mapOf,canEnd,I,W,H,FO,apMax,canAct,who,find:()=>{try{return find}catch(e){return null}}};\n"
# The game script sits in a {} block, so the copy under test gets one probe line
at=SRC.index('// ===== start:'); (OUT/f'page-{KEY}.html').write_text(SRC[:at]+HOOK+SRC[at:],encoding='utf-8'); PAGE=(OUT/f'page-{KEY}.html').as_uri()
def states():
    """Prepared solo saves (a fight, a chest, a level-up, the boss, nearly won, nearly lost), made once a page by gen.js from the page's own rules"""
    f=OUT/f'states-{KEY}.json'
    if not f.exists():
        r=subprocess.run(['node',str(HERE/'gen.js')],capture_output=True,env={**os.environ,'PAGE':str(SRCFILE)})
        if r.returncode: sys.exit('gen.js failed: '+r.stderr.decode()[-600:])
        f.write_bytes(r.stdout)
    return json.loads(f.read_text())
STATES=None
SIZES=[dict(name='1280x860',w=1280,h=860,touch=False),dict(name='375x667',w=375,h=667,touch=True),dict(name='844x390',w=844,h=390,touch=True)]
STARTS=['fresh1','fresh3','fresh6','fight','chest','pick','boss','nearwin','nearloss']
CLS=['knight','ranger','mage','cleric','rogue','warlock']
INIT="""(()=>{let a=%d;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
window.__lc=0;const A=EventTarget.prototype.addEventListener,R=EventTarget.prototype.removeEventListener;EventTarget.prototype.addEventListener=function(...a){window.__lc++;return A.apply(this,a)};EventTarget.prototype.removeEventListener=function(...a){window.__lc--;return R.apply(this,a)};
window.addEventListener('unhandledrejection',e=>console.error('UNHANDLED '+(e.reason&&e.reason.stack||e.reason)));})()"""
SETTLE="()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r))))"
# What the stream may aim at. r: a random number from the stream, so the page adds no dice of its own
INFO="""r=>{const T=window.T,S=T.S(),vw=innerWidth,vh=innerHeight,o={vw,vh,btns:[],rows:[],smart:[],cv:null,other:[]};
const vis=e=>e.getClientRects().length>0,mid=e=>{const b=e.getBoundingClientRect();return{x:Math.round(b.left+b.width/2),y:Math.round(b.top+b.height/2)}},on=p=>p.x>=0&&p.y>=0&&p.x<vw&&p.y<vh;
for(const b of document.querySelectorAll('button,summary,input,a[href]')){if(!vis(b)||b.disabled)continue;const p=mid(b);if(!on(p)){if(p.x>=0&&p.x<vw)o.other.push(p.y);continue}p.k=(b.dataset.fk||b.id||b.className||b.tagName)+'';p.x2=b.tagName+'|'+(b.textContent||'').trim().slice(0,30);o.btns.push(p)}
for(const b of document.querySelectorAll('.prow,#log,#turnbox,.hc,.srow,#foe')){if(!vis(b))continue;const p=mid(b);if(on(p))o.rows.push(p)}
const cv=document.querySelector('#cv'),mw=document.querySelector('#mapw');if(!cv||!vis(cv))return o;const c=cv.getBoundingClientRect(),m=mw.getBoundingClientRect();
const box={l:Math.max(0,c.left,m.left),t:Math.max(0,c.top,m.top),r:Math.min(vw,c.right,m.right),b:Math.min(vh,c.bottom,m.bottom)};if(box.r-box.l>4&&box.b-box.t>4)o.cv=box;else return o;
const G=T.G();if(!S||S.phase!=='play'||!G)return o;const W=T.W,H=T.H,I=T.I,at=(i,k)=>{const[x,y]=G.c(i%W,(i/W)|0),p={x:Math.round(c.left+x),y:Math.round(c.top+y),k};if(p.x>box.l&&p.x<box.r&&p.y>box.t&&p.y<box.b)o.smart.push(p)};
const h=T.selHero();let R=[];try{const P=T.reach();for(let i=0;i<W*H;i++)if(P.d[i]>0&&h&&T.canEnd(S,i%W,(i/W)|0,h))R.push(i)}catch(e){}
const tg=[];S.foes.forEach(f=>tg.push(I(f.x,f.y)));S.loot.forEach(l=>{if(!l.used)tg.push(I(l.x,l.y))});
for(let i=0;i<W*H;i++)if(S.seen[i]!=='1'&&T.mapOf(S).t[i])tg.push(i);
const hd=(a,b)=>{const ax=a%W,ay=(a/W)|0,bx=b%W,by=(b/W)|0,q=(x,y)=>x-((y-(y&1))>>1),aq=q(ax,ay),bq=q(bx,by);return Math.max(Math.abs(aq-bq),Math.abs(ay-by),Math.abs(aq+ay-bq-by))};
if(R.length&&tg.length){const t=tg[Math.floor(r*tg.length)];let best=R[0];for(const i of R)if(hd(i,t)<hd(best,t))best=i;at(best,'to');at(best,'to');at(best,'to');at(R[Math.floor(r*R.length)],'reach')}
if(T.skillSel()){const L=[...T.lit().keys()];if(L.length){at(L[Math.floor(r*L.length)],'aim');at(L[Math.floor(r*L.length)],'aim');const F=L.filter(i=>S.foes.some(f=>I(f.x,f.y)===i));if(F.length){at(F[Math.floor(r*F.length)],'aimfoe');at(F[Math.floor(r*F.length)],'aimfoe');at(F[Math.floor(r*F.length)],'aimfoe')}}}
if(S.foes.length){const f=S.foes[Math.floor(r*S.foes.length)];at(I(f.x,f.y),'foe')}
if(S.heroes.length){const a=S.heroes[Math.floor(r*S.heroes.length)];at(I(a.x,a.y),'hero')}
return o}"""
CHECK="""([full,keyed])=>{const T=window.T,S=T.S(),f=[],$=q=>document.querySelector(q),o={f,ph:S?S.phase:'',fl:S?S.floor:0,mode:S?S.mode:'',seed:S?S.seed:0,rev:S?S.rev:0,cr:S?S.created:0};
const canon=x=>JSON.stringify(x,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
if(S){let ok=false;try{ok=T.okState(S)}catch(e){f.push('okState threw: '+e.message)}if(!ok)f.push('okState: the state in memory is refused');
  let back=null;try{back=T.loadState(JSON.parse(JSON.stringify(S)))}catch(e){f.push('loadState threw: '+e.message)}
  if(!back)f.push('roundtrip: loadState refuses the state in memory');else{const a=JSON.parse(canon(back)),b=JSON.parse(canon(S));delete a.solo;delete b.solo;const d=Object.keys({...a,...b}).filter(k=>JSON.stringify(a[k])!==JSON.stringify(b[k]));if(d.length)f.push('roundtrip: loadState changes '+d.join(',')+' :: '+d.map(k=>JSON.stringify(b[k]).slice(0,150)+' -> '+JSON.stringify(a[k]).slice(0,150)).join(' | '))}
  if(S.phase==='play'){const m=T.mapOf(S),seen=new Set(),n=S.heroes.length;
    for(const u of[...S.heroes.filter(h=>!h.down),...S.foes]){const k=T.I(u.x,u.y);if(seen.has(k))f.push('units: two living units on hex '+u.x+','+u.y);seen.add(k);if(!m.t[k])f.push('units: a unit inside a wall');if(!(u.hp>0))f.push('units: a living unit without health');if(u.hp>u.mhp)f.push('limits: hp '+u.hp+' above mhp '+u.mhp)}
    for(const h of S.heroes){if(h.down&&h.hp!==0)f.push('units: a fallen hero with health');if(!Number.isInteger(h.ap)||h.ap<0||h.ap>T.apMax(n))f.push('limits: ap '+h.ap);if(!Number.isInteger(h.mp)||h.mp<0||S.mode==='combat'&&h.mp>h.mv)f.push('limits: mp '+h.mp+' of '+h.mv);if(!Number.isInteger(h.hp)||h.hp<0)f.push('limits: hp '+h.hp)}
    if(S.mode==='explore'&&S.heroes.some(h=>h.down))f.push('units: a fallen hero outside combat');if(S.heroes.every(h=>h.down))f.push('units: the run goes on with nobody standing');if(S.mode==='combat'&&!S.foes.some(x=>x.awake))f.push('units: a fight without foes')}
  if(S.solo&&location.hash==='#solo'){const raw=localStorage.getItem('hexdelve-solo');if(raw===null){if(S.rev>0)f.push('save: nothing stored for a run at rev '+S.rev)}else{let st=null;try{st=JSON.parse(raw)}catch(e){}if(!st)f.push('save: stored run is no JSON');else if(canon(st)!==canon(S)){if(!(S.rev===0&&st.created!==S.created)){const a=st,b=JSON.parse(JSON.stringify(S)),d=Object.keys({...a,...b}).filter(k=>canon(a[k])!==canon(b[k]));f.push('save: stored run differs from memory in '+d.join(',')+' (stored rev '+st.rev+', memory rev '+S.rev+')')}}}}}
const a=document.activeElement;if(keyed&&a&&a!==document.body&&a!==document.documentElement&&(!a.isConnected||a.disabled||a.closest('[hidden]')||a.closest('[inert]')||a.getClientRects().length===0))f.push('focus: on a hidden or disabled element '+a.tagName+'#'+a.id+'.'+a.className+'['+(a.dataset.fk||'')+']');
if(!full)return o;
const vis=e=>!!e&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden',use=e=>vis(e)&&!e.disabled&&!e.closest('[inert]'),free=e=>{const r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||y<0||x>=innerWidth||y>=innerHeight)return true;const t=document.elementFromPoint(x,y);return!!t&&(e.contains(t)||t.closest('button')===e)};
const shown=['home','wait','lobby','game'].filter(id=>!$('#'+id).hidden);o.screen=shown.join('+');if(shown.length!==1)f.push('stuck: screens shown: '+shown.join('+'));
const need=(q,why)=>{const e=[...document.querySelectorAll(q)].find(use);if(!e)f.push('stuck: '+why+' (no usable '+q+')');else if(!free(e)){const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2),nm=t?t.tagName+(t.id?'#'+t.id:'')+(t.className&&typeof t.className==='string'?'.'+t.className.split(' ').join('.'):''):'nothing';f.push('stuck: '+why+' ('+q+' is covered by '+nm+')')}return e};
if(shown[0]==='home')need('#solo','home without Play solo');if(shown[0]==='wait')need('#waitb','waiting screen without its button');
if(shown[0]==='lobby'){need('#leave','party room without Leave');if(S&&S.heroes.length)need('#startb','party room with heroes and no Start');else need('#addb','empty party room without Add')}
if(shown[0]==='game'&&S){const ov=!$('#over').hidden;if(S.phase==='won'||S.phase==='lost'){if(!ov)f.push('stuck: run over without the end screen');need('#ovb','end screen without its button')}
  else if(S.phase==='play'){if(ov)f.push('stuck: end screen over a running game');if($('.play').inert)f.push('stuck: the game is inert while the run goes on');
    if(!$('#find').hidden&&![...$('#find').querySelectorAll('button')].some(use))f.push('stuck: chest panel without a usable button');if(!$('#lvl').hidden&&![...$('#lvl').querySelectorAll('button')].some(use))f.push('stuck: level-up panel without a usable button');
    if(S.mode==='combat')need('[data-fk=end],[data-fk=endno],[data-fk=endnow]','fight without End turn')}
  else f.push('stuck: game screen in phase '+S.phase)}
const de=document.documentElement;if(de.scrollWidth>de.clientWidth+1||scrollX>0)f.push('hscroll: page scrolls sideways by '+(de.scrollWidth-de.clientWidth)+' at '+innerWidth+'x'+innerHeight+' (scrollX '+scrollX+')');
const bad=/\\bundefined\\b|\\bNaN\\b|\\[object Object\\]/,txt=document.body.innerText+'\\n'+$('#say').textContent+'\\n'+[...document.querySelectorAll('[aria-label],[title]')].map(e=>(e.getAttribute('aria-label')||'')+' '+(e.title||'')).join('\\n'),mm=txt.match(bad);if(mm){const i=mm.index;f.push('text: "'+txt.slice(Math.max(0,i-70),i+40).replace(/\\n/g,' / ')+'"')}
o.nodes=document.getElementsByTagName('*').length;o.lc=window.__lc;return o}"""
KEYS=['ArrowLeft','ArrowRight','ArrowUp','ArrowDown']*4+['Enter']*5+[' ']*3+['Tab']*5+['Shift+Tab']*2+['Escape']*3+['f','f','e','e','?','n','n','1','1','2','2','3','3','4','Home','5','0','a','q','z','x','Backspace','Delete','PageDown','End']
RES={False:[(1280,860),(860,1280),(1024,768),(900,700),(1440,900),(800,600),(1060,700),(640,480)],True:[(375,667),(667,375),(844,390),(390,844),(320,568),(568,320),(412,915)]}
def gen(page,R,touch):
    r=R.random(); info=page.evaluate(INFO,R.random()); vw,vh=info['vw'],info['vh']; tap='tap' if touch and R.random()<.9 else 'click'
    pt=lambda p:[p['x'],p['y']]
    def target():
        q=R.random(); B=info['btns']; cv=info['cv']
        if q<.36 and info['smart']: return pt(R.choice(info['smart']))
        if q<.46 and cv: return [R.randint(int(cv['l'])+1,int(cv['r'])-1),R.randint(int(cv['t'])+1,int(cv['b'])-1)]
        if q<.86 and B:
            w=[.04 if re.search(r'give up|leave|new party|^A\\||home|join',b['x2'],re.I) or b['k'] in('newp','leave','joinc') else 3 if re.search(r'end turn|end the|descend|yes',b['x2'],re.I) else 2 if b['k'].startswith('sk') else 1 for b in B]; return pt(R.choices(B,w)[0])
        if q<.94 and info['rows']: return pt(R.choice(info['rows']))
        return [R.randint(0,vw-1),R.randint(0,vh-1)]
    if info['other'] and R.random()<.07: return ['scroll','',0,int(R.choice(info['other'])-vh/2)]  # a swipe that brings a control further down or up into view
    if r<.74: return [tap,*target()]
    if r<.88: return ['key',R.choice(KEYS)]
    if r<.90: return ['hold',R.choice(['ArrowLeft','ArrowRight','ArrowDown','Enter',' ','Tab','e','n','1','f','Escape']),R.randint(3,12)]
    if r<.925: return ['taps' if tap=='tap' else 'multi',*target(),R.randint(2,5)]
    if r<.945: return ['split',*target(),R.choice(['n','Escape','1','2','f','Enter','e','Tab','ArrowRight'])]
    if r<.957: return ['scroll',R.choice(['#mapw','','.side']),R.randint(-300,300),R.randint(-500,500)]
    if r<.969: w,h=R.choice(RES[touch]); return ['resize',w,h]
    if r<.975: return ['flip']
    if r<.983: return ['reload']
    if r<.989: return ['wait',R.choice([120,450,900])]
    if r<.993: return ['tabprobe']
    if r<.997: return ['type',R.choice(['Zq',"O'x",'<b>k</b>','&amp;','x'*40,'  ','Ünï 🙂'])]
    return ['hash',R.choice(['','solo','solo'])]
def do(page,e):
    k=e[0]; K=page.keyboard; M=page.mouse
    if k=='click': M.click(e[1],e[2])
    elif k=='tap': page.touchscreen.tap(e[1],e[2])
    elif k=='taps':
        for _ in range(e[3]): page.touchscreen.tap(e[1],e[2])
    elif k=='multi': M.click(e[1],e[2],click_count=e[3])
    elif k=='key': K.press(e[1])
    elif k=='hold':
        for _ in range(e[2]): K.down(e[1])
        K.up(e[1])
    elif k=='split': M.move(e[1],e[2]); M.down(); K.press(e[3]); M.up()
    elif k=='scroll': page.evaluate("([q,x,y])=>{const t=q?document.querySelector(q):window;if(t)t.scrollBy(x,y)}",e[1:])
    elif k=='resize': page.set_viewport_size(dict(width=e[1],height=e[2]))
    elif k=='flip': v=page.viewport_size; page.set_viewport_size(dict(width=v['height'],height=v['width']))
    elif k=='reload': page.reload(); page.evaluate(SETTLE)
    elif k=='wait': page.wait_for_timeout(e[1])
    elif k=='tabprobe':
        for _ in range(3): K.press('Tab')
    elif k=='type': K.type(e[1])
    elif k=='hash': page.evaluate("h=>{location.hash=h}",e[1])
CANON="()=>{const S=window.T.S();if(!S||!S.solo||location.hash!=='#solo')return null;return JSON.stringify(S,(k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v)}"
FOCUS="()=>{const a=document.activeElement;if(!a||a===document.body)return'';if(!window.__fid)window.__fid=new WeakMap();if(!window.__fid.has(a))window.__fid.set(a,Math.random());return a.tagName+window.__fid.get(a)}"
def session(br,spec,events=None,n=500,deadline=None,quiet=False):
    """Plays one session. events: a recorded stream to replay, else n fresh ones from the seed. Returns dict(fail, step, log, stats)."""
    global STATES
    if STATES is None: STATES=states()
    sz=next(s for s in SIZES if s['name']==spec['size']); R=random.Random(spec['seed'])
    o=dict(viewport=dict(width=sz['w'],height=sz['h']),has_touch=sz['touch'],is_mobile=sz['touch'],device_scale_factor=2 if sz['touch'] else 1)
    if ENGINE=='firefox': o.pop('is_mobile')   # Playwright's Firefox has no is_mobile
    ctx=br.new_context(**o)
    ctx.add_init_script(INIT%spec['seed']); page=ctx.new_page(); errs=[]
    def err(t):
        if NOISE(t): QUIET[0]+=1
        else: errs.append(t)
    page.on('pageerror',lambda e:err('pageerror: '+str(e)[:300])); page.on('console',lambda m:err('console: '+m.text[:300]) if m.type=='error' else None)
    st=dict(scr={},events=0,runs=set(),floor=0,won=0,lost=0,nodes=[],lc=[],maxnodes=0); log=[]; fail=None; last=''
    try:
        page.goto(PAGE); page.evaluate(SETTLE); start=spec['start']
        if start.startswith('fresh'):
            page.click('#solo')
            if ENGINE=='firefox': page.wait_for_timeout(450)   # Firefox scrolls each target to the middle: two quick clicks there count as the page's double tap (twice())
            for i in range(int(start[5:])): page.click('.cls[data-k=%s]'%R.choice(CLS)); page.wait_for_timeout(450); page.click('#addb'); page.wait_for_timeout(450)
            page.click('#startb'); page.wait_for_timeout(450)
        else:
            L=STATES[start]; S=L[spec['seed']%len(L)]['S']; page.evaluate("s=>localStorage.setItem('hexdelve-solo',s)",json.dumps(S)); page.goto('about:blank'); page.goto(PAGE+'#solo')
        page.evaluate(SETTLE); o=page.evaluate(CHECK,[True,False])
        if errs or o['f']: fail='setup: '+'; '.join(errs+o['f'])
        i=0; total=len(events) if events is not None else n
        while not fail and i<total:
            if deadline and time.time()>deadline: break
            e=events[i] if events is not None else gen(page,R,sz['touch']); log.append(e); before=None
            if e[0]=='reload': before=page.evaluate(CANON)
            if e[0]=='tabprobe': f0=page.evaluate(FOCUS); over=page.evaluate("()=>!document.querySelector('#over').hidden")
            do(page,e); i+=1; st['events']+=e[3] if e[0]=='taps' else e[2] if e[0]=='hold' else 3 if e[0]=='tabprobe' else 1
            full=i%20==0 or e[0] in('reload','resize','flip','hash') or i==total
            if full: page.evaluate(SETTLE)
            o=page.evaluate(CHECK,[full,e[0] in('key','hold','tabprobe','split','type')])
            if any(x.startswith('focus: on') for x in o['f']):  # the browser takes the focus off a hidden element with its next frame: only what stays counts
                page.evaluate(SETTLE); o2=page.evaluate(CHECK,[False,True]); keep=[x for x in o2['f'] if x.startswith('focus: on')]; o['f']=[x for x in o['f'] if not x.startswith('focus: on')]+keep
            F=errs+o['f']
            if e[0]=='reload' and before:
                after=page.evaluate(CANON)
                if after!=before and json.loads(before)['rev']>0:
                    a,b=json.loads(before),json.loads(after or '{}'); F.append('reload: the run changed in '+','.join(k for k in set(a)|set(b) if a.get(k)!=b.get(k))+' :: '+' | '.join('%s: %s -> %s'%(k,json.dumps(a.get(k))[:120],json.dumps(b.get(k))[:120]) for k in set(a)|set(b) if a.get(k)!=b.get(k)))
            if e[0]=='tabprobe' and not over:
                f1=page.evaluate(FOCUS)
                if f0 and f0==f1 and page.evaluate("()=>document.querySelectorAll('button:not([disabled]),input,summary,[tabindex=\"0\"]').length")>2:
                    page.keyboard.press('Tab'); f2=page.evaluate(FOCUS); page.keyboard.press('Tab'); f3=page.evaluate(FOCUS)
                    # Past the page's last tab stop Chromium hands the focus to the browser and wraps; headless Firefox keeps it where it is (2026-12-31). So only a trap that also holds Shift+Tab is flagged; the page blocks neither key
                    if f2==f0 and f3==f0:
                        page.keyboard.press('Shift+Tab')
                        if page.evaluate(FOCUS)==f0: F.append('focus: Tab does not leave '+f0)
            if o['ph']=='play': st['runs'].add((o['cr'],o['seed'])); st['floor']=max(st['floor'],o['fl'])
            if o['ph']!=last:
                if o['ph']=='won': st['won']+=1
                if o['ph']=='lost': st['lost']+=1
                last=o['ph']
            if full and 'screen' in o: kk=o['screen']+'/'+o['ph']+'/'+o['mode']; st['scr'][kk]=st['scr'].get(kk,0)+1
            if full and 'nodes' in o:
                st['maxnodes']=max(st['maxnodes'],o['nodes']); st['nodes'].append(o['nodes']); st['lc'].append(o['lc'])
                if o['nodes']>6000: F.append('growth: %d DOM nodes'%o['nodes'])
                if o['lc']>400: F.append('growth: %d listeners'%o['lc'])
            if F: fail=F[0]+((' (+%d more: %s)'%(len(F)-1,' ;; '.join(x[:160] for x in F[1:4]))) if len(F)>1 else '')
            errs.clear()
    except Exception as x:
        fail='harness: '+repr(x)[:400]
    finally:
        try: ctx.close()
        except Exception: pass
    st['runs']=len(st['runs']); return dict(fail=fail,step=len(log),log=log,stats=st)
sig=lambda f:f.split(':')[0] if f else f
def main():
    cmd=sys.argv[1]
    with sync_playwright() as p:
        br=getattr(p,ENGINE).launch()   # one page at a time: pages sharing one Firefox take the window's activation from each other
        if cmd=='run':
            first,count,n,mins=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]); only=sys.argv[6].split(',') if len(sys.argv)>6 else [s['name'] for s in SIZES]; end=time.time()+mins*60; tot={s['name']:0 for s in SIZES}; agg=dict(runs=0,floor=0,won=0,lost=0,maxnodes=0,sessions=0); fails=[]
            for k in range(first,first+count):
                if time.time()>end: break
                if SIZES[k%3]['name'] not in only: continue
                spec=dict(size=SIZES[k%3]['name'],start=STARTS[(k//3)%len(STARTS)],seed=1000+k); t=time.time(); r=session(br,spec,n=n,deadline=end); s=r['stats']
                tot[spec['size']]+=s['events']; agg['sessions']+=1; agg['runs']+=s['runs']; agg['floor']=max(agg['floor'],s['floor']); agg['won']+=s['won']; agg['lost']+=s['lost']; agg['maxnodes']=max(agg['maxnodes'],s['maxnodes'])
                print(json.dumps(dict(k=k,**spec,ev=s['events'],steps=r['step'],runs=s['runs'],floor=s['floor'],won=s['won'],lost=s['lost'],nodes=[min(s['nodes'] or [0]),max(s['nodes'] or [0])],lc=[min(s['lc'] or [0]),max(s['lc'] or [0])],secs=round(time.time()-t,1),scr=s['scr'],fail=r['fail'])),flush=True)
                if r['fail']: (OUT/('fail-%d.json'%k)).write_text(json.dumps(dict(spec=spec,fail=r['fail'],events=r['log']))); fails.append(k)
            print('TOTAL',json.dumps(dict(engine=ENGINE,events=tot,all=sum(tot.values()),**agg,fails=fails,**({'resizeobserver_loop':QUIET[0]} if ENGINE!='chromium' else {}))),flush=True)
        elif cmd=='replay':
            d=json.loads(pathlib.Path(sys.argv[2]).read_text())
            for _ in range(int(sys.argv[3]) if len(sys.argv)>3 else 2): r=session(br,d['spec'],events=d['events']); print(r['step'],r['fail'],flush=True)
        elif cmd=='reduce':
            d=json.loads(pathlib.Path(sys.argv[2]).read_text()); want=sig(d['fail']); ev=d['events']; end=time.time()+float(sys.argv[3] if len(sys.argv)>3 else 4)*60
            def bad(E):
                r=session(br,d['spec'],events=E); return sig(r['fail'])==want and r
            r=bad(ev)
            if not r: print('does not replay:',want); return
            ev=ev[:r['step']]; print('replays at',len(ev),flush=True); n=2
            while len(ev)>=2 and time.time()<end:
                c=max(1,len(ev)//n); cut=False
                for i in range(0,len(ev),c):
                    E=ev[:i]+ev[i+c:]; r=bad(E) if E else None
                    if r: ev=E[:r['step']]; n=max(n-1,2); cut=True; print('down to',len(ev),flush=True); break
                    if time.time()>end: break
                if not cut:
                    if c==1: break
                    n=min(len(ev),n*2)
            twice=[bool(bad(ev)) for _ in range(2)]; print('MIN',len(ev),'confirmed',twice,json.dumps(ev)); pathlib.Path(sys.argv[2]+'.min.json').write_text(json.dumps(dict(spec=d['spec'],fail=d['fail'],events=ev,confirmed=twice)))
        br.close()
if __name__=='__main__':
    if len(sys.argv)<3 or sys.argv[1] not in('run','replay','reduce') or sys.argv[1]=='run' and len(sys.argv)<6: sys.exit('Usage: python3 monkey.py run <first session> <sessions> <events per session> <minutes> [sizes] | replay <failure file> [n] | reduce <failure file> [minutes]')
    main()

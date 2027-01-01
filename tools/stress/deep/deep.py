# Deep-play tester for solo Hexdelve: the repo's bot decides, real input on the page carries it out (mouse, touch or keys only), with reloads, flips, foe cards and monkey bursts on the side.
# After every action the page's state is held against the rules played on a copy, and what the screen shows against the state.
# Reads the page (PAGE in the environment, else index.html of the repo) and tests/bot.js, writes only to out/ next to itself (or OUT).
# Usage: python3 deep.py run <name> <WxH> <mouse|touch|kb> <heroes> <seed> [max seconds] [max actions]     one run: a RESULT line, out/res-<name>.json, and out/fail-<name>-<n>.json for each kind of failure
#        python3 deep.py batch <file>     one run a line: name WxH mode heroes seed seconds (batch.txt is tonight's first round, about 27 minutes)
#        python3 deep.py sum              a line a run and totals a size and input, from the res files in out/
# ENGINE=firefox or ENGINE=webkit plays in Playwright's Firefox or WebKit (default chromium); output then goes to out/<engine>/. See the README
# LAPSE=0.5: the bot loses half its turns to mistakes, so runs are lost and the end screens get played too (default 0.1)
import glob, hashlib, json, os, pathlib, random, sys, time
from playwright.sync_api import sync_playwright
HERE=pathlib.Path(__file__).resolve().parent; REPO=HERE.parents[2]; ENGINE=os.environ.get('ENGINE','chromium')
if ENGINE not in('chromium','firefox','webkit'): sys.exit('ENGINE is chromium, firefox or webkit')
OUT=pathlib.Path(os.environ.get('OUT') or (HERE/'out' if ENGINE=='chromium' else HERE/'out'/ENGINE)); OUT.mkdir(parents=True,exist_ok=True)
# WebKit reports a harmless ResizeObserver loop on desktop resizes, which Chromium's pageerror never shows (BACKLOG 79): off Chromium it is counted, not failed
NOISE=lambda t:ENGINE!='chromium' and 'ResizeObserver loop' in t
SRCFILE=pathlib.Path(os.environ.get('PAGE') or REPO/'index.html'); SRC=SRCFILE.read_text(encoding='utf-8'); BOT=(REPO/'tests'/'bot.js').read_text()
NAMES=['W','H','I','CL','SK','FO','UP','apply','paths','mapOf','canEnd','seenFrom','SIGHT','canUse','worth','skillOk','skOf','skRange','cellsWithin','validTarget','foeAt','mendAt','hd','sees','field','rng','okState','loadState','apMax','canAct','canStill','heroAt','vis','intentTxt','intent','effects','foeName','FLOORS','live','Math']
HOOK=(HERE/'hook.js').read_text().replace("LAPSE:'0.1'","LAPSE:'%s'"%os.environ.get('LAPSE','0.1')).replace('/*NAMES*/',','.join(f"{n}:typeof {n}!=='undefined'?{n}:undefined" for n in NAMES)).replace('/*BOT*/',BOT)
KEY=hashlib.sha1((SRC+HOOK).encode()).hexdigest()[:8]  # names the hooked copy of this page
at=SRC.index('// ===== start:'); (OUT/f'page-{KEY}.html').write_text(SRC[:at]+HOOK+'\n'+SRC[at:],encoding='utf-8'); PAGE=(OUT/f'page-{KEY}.html').as_uri()
INIT="""(()=>{let k=0;try{k=+(sessionStorage.getItem('x-rl')||0);sessionStorage.setItem('x-rl',k+1)}catch(e){}let a=(%d+k*7919)|0;const f=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};f.get=()=>a;f.set=v=>{a=v};Math.random=f;
window.addEventListener('unhandledrejection',e=>console.error('UNHANDLED '+(e.reason&&e.reason.stack||e.reason)));})()"""
CLS=['knight','ranger','mage','cleric','rogue','warlock']
class Redo(Exception): pass
class Run:
    def __init__(s,br,name,size,mode,n,seed,maxs=300,maxa=100000,state=None):
        s.name,s.mode,s.n,s.seed=name,mode,n,seed; w,h=map(int,size.split('x')); s.w,s.h=w,h; s.R=random.Random(seed); s.touch=mode=='touch'
        o=dict(viewport=dict(width=w,height=h),has_touch=s.touch,is_mobile=s.touch,device_scale_factor=2 if s.touch else 1)
        if ENGINE=='firefox': o.pop('is_mobile')   # Playwright's Firefox has no is_mobile
        s.ctx=br.new_context(**o)
        s.ctx.add_init_script(INIT%seed); s.pg=s.ctx.new_page(); s.errs=[]; s.pg.clock.install()
        s.quiet=0
        def err(t):
            if NOISE(t): s.quiet+=1
            else: s.errs.append(t)
        s.pg.on('pageerror',lambda e:err('pageerror: '+str(e)[:300])); s.pg.on('console',lambda m:err('console: '+m.text[:300]) if m.type=='error' else None)
        s.trace=[]; s.fails=[]; s.sigs=set(); s.notes=[]; s.st=dict(actions=0,inputs=0,reloads=0,flips=0,cards=0,pins=0,monkeys=0,hovers=0,deep=0,sleepers=0,redo=0,won=0,lost=0); s.maxs,s.maxa=maxs,maxa; s.state=state; s.flipped=False; s.log=[]; s.sp_seen=[]
    def ev(s,js,arg=None): return s.pg.evaluate(js,arg)
    def ff(s,ms=450): s.pg.clock.fast_forward(ms)
    def ui(s): return s.ev('()=>T.ui()')
    def note(s,t):
        if len(s.notes)<60: s.notes.append(t)
    def fail(s,what,ctx=None):
        sig=what.split(' ::')[0][:90]
        if sig in s.sigs: return
        s.sigs.add(sig); k=len(s.fails); d=dict(run=s.name,step=s.st['actions'],what=what,ctx=ctx,mode=s.mode,size=[s.pg.viewport_size['width'],s.pg.viewport_size['height']],seed=s.seed,tail=s.log[-12:])
        d['trace']=s.trace[:]
        try: d['diag']=s.ev("()=>({screen:['home','wait','lobby','game'].filter(id=>!document.querySelector('#'+id).hidden),hash:location.hash,sy:scrollY,vw:innerWidth,vh:innerHeight,now:Math.round(performance.now()),ends:[...document.querySelectorAll('[data-fk^=end]')].map(b=>[b.dataset.fk,b.disabled,Math.round(b.getBoundingClientRect().top)]),find:!document.querySelector('#find').hidden,lvl:!document.querySelector('#lvl').hidden,toast:document.querySelector('#toast').hidden?'':document.querySelector('#toast').textContent,act:document.activeElement.tagName,rev:T.S()&&T.S().rev})")
        except Exception as e: d['diag']=str(e)
        try: d['pre']=s.ev('()=>X.pre()'); d['ui']=s.ui()
        except Exception as e: d['pre']=None
        (OUT/f'fail-{s.name}-{k}.json').write_text(json.dumps(d)); s.fails.append(what); print('  FAIL',s.name,'step',s.st['actions'],what[:600],flush=True)
    # ---- real input
    def tap(s,x,y,wait=450):
        s.st['inputs']+=1
        if len(s.trace)<40: s.trace.append(['tap',round(x),round(y),s.ev("([x,y])=>{const e=document.elementFromPoint(x,y);return (e?(e.dataset.fk||e.id||e.className||e.tagName)+'':'none')+' sy'+Math.round(scrollY)+' t'+Math.round(performance.now())}",[x,y])])
        if s.touch: s.pg.touchscreen.tap(x,y)
        else: s.pg.mouse.move(x,y); s.pg.mouse.click(x,y)
        s.ff(wait)
    def key(s,k,wait=60):
        s.st['inputs']+=1
        if len(s.trace)<40: s.trace.append(['key',k])
        s.pg.keyboard.press(k); s.ff(wait)
    def kb_to(s,q):
        n=s.ev('q=>X.tabs(q)',q)
        if n is None: return False
        if n!=9999:
            for _ in range(abs(n)): s.key('Tab' if n>0 else 'Shift+Tab',20)
            if s.ev("q=>!!document.activeElement&&document.activeElement.matches(q)",q): return True
        for _ in range(160):
            s.key('Tab',20)
            if s.ev("q=>!!document.activeElement&&document.activeElement.matches(q)",q): return True
        return False
    def press(s,q,why=''):
        """Presses the button q: a tap or click at its middle, or Tab to it and Enter."""
        if s.mode=='kb':
            if not s.kb_to(q): s.note(f'kb: no way to {q} ({why})'); return False
            s.ff(450); s.key('Enter',450); return True
        for _ in range(3):
            b=s.ev('q=>X.btn(q)',q)
            if not b: return False
            time.sleep(.04); s.ff(30); b=s.ev('q=>X.btn(q)',q)
            if not b: return False
            if b['ok']: s.tap(b['x'],b['y']); return True
            if b['cover'] in('find','lvl') and not q.startswith('#'+b['cover']): s.close_panel(b['cover'])
            elif b['cover']=='foe': s.close_card()
            else: s.note(f'covered: {q} by {b["cover"]} ({why})'); return False
        return False
    def close_panel(s,which):
        q='#find [data-fk=close]' if which=='find' else '#lvl [data-fk=later]'
        if s.mode=='kb': s.key('Escape',200)
        else:
            b=s.ev('q=>X.btn(q)',q)
            if b and b['ok']: s.tap(b['x'],b['y'])
    def close_card(s):
        if s.mode=='kb': s.key('Escape',200); return
        b=s.ev("()=>{const c=document.querySelector('#foe');if(c.hidden)return null;const r=c.getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+Math.min(r.height/2,20)}}")
        if not b: return
        if not s.touch and not s.ui()['pinned']: s.pg.mouse.move(3,3); s.ff(100); return
        s.tap(b['x'],b['y'])
    def hexpt(s,x,y):
        """Screen point of hex x,y, scrolled into reach and free of anything lying over it."""
        for _ in range(4):
            p=s.ev('([x,y])=>X.show(x,y)',[x,y])
            time.sleep(.04); s.ff(30); p=s.ev('([x,y])=>X.pt(x,y)',[x,y])   # a real frame: what a scroll moves (the foe card) is in place before the finger comes down
            if p['top']=='cv': return p
            if p['top']=='foe': s.close_card()
            elif p['top'] in('find','lvl'): s.close_panel(p['top'])
            else: s.ff(100)
        return None
    def select(s,h,d):
        u=s.ui()
        if u['sel']==h: return True
        if s.mode=='kb':
            if u['afk'] in('find','lvl') or s.ev("()=>!!document.activeElement.closest('.find')"): s.key('Escape',200)
            for _ in range(8):
                s.key('n',1600)
                if s.ui()['sel']==h: return True
            if s.press(f'.prow[data-fk="p{h}"]','select'): return s.ui()['sel']==h
            return False
        if s.R.random()<.4 and not u['skillSel'] and d.get('hero'):
            p=s.hexpt(d['hero']['x'],d['hero']['y'])
            if p: s.tap(p['x'],p['y'])
            if s.ui()['sel']==h: return True
        s.press(f'.prow[data-fk="p{h}"]','select'); return s.ui()['sel']==h
    def clear_skill(s):
        u=s.ui()
        if not u['skillSel']: return
        if s.mode=='kb': s.key('Escape',200)
        elif s.mode=='mouse' and s.R.random()<.5:
            b=s.ev("()=>{const r=document.querySelector('#mapw').getBoundingClientRect();return{x:r.left+40,y:Math.max(r.top,0)+40}}"); s.pg.mouse.click(b['x'],b['y'],button='right'); s.ff(200)
        else: s.press(f'[data-fk="sk{u["skillSel"]}"]','put skill away')
        if s.ui()['skillSel']: s.key('Escape',200)
    def cursor_to(s,x,y,W):
        u=s.ui()
        if not u['onMap']: return False
        cx,cy=u['cur']%W,u['cur']//W; mv=[('ArrowRight' if x>cx else 'ArrowLeft')]*abs(x-cx)+[('ArrowDown' if y>cy else 'ArrowUp')]*abs(y-cy)
        if s.R.random()<.5: mv.reverse()
        for k in mv: s.key(k,20)
        u=s.ui(); return u['cur']==y*W+x and u['onMap']
    def on_map(s,d):
        """Keyboard: the cursor on the map, at the chosen hero."""
        u=s.ui()
        if u['onMap']: return True
        if s.ev("()=>!!document.activeElement.closest('.find')"): s.key('Escape',200)
        if s.R.random()<.5 and s.kb_to('#cv'): s.ff(200); return s.ui()['onMap']
        for _ in range(max(1,len(d['owned']))): s.key('n',1600)
        u=s.ui(); return u['onMap'] and u['sel']==d['a']['h']
    # ---- one bot action by real input
    def carry(s,d):
        a=d['a']; t=a['t']; W=d['W']; u=d['ui']
        if d['findOpen'] and t!='equip' and s.R.random()<.5: s.close_panel('find')
        if t=='pick':
            if not(d['lvl'] and u['pickFor']==a['h']):
                if s.ev("()=>!document.querySelector('#find').hidden"): s.close_panel('find')
                if s.ev("()=>!document.querySelector('#lvl').hidden"):
                    if s.ui()['pickFor']!=a['h']: raise Redo()
                else:
                    if not s.select(a['h'],d): return 'no select'
                    if not s.press('.side [data-fk=lvl]','open level-up'): return 'no level-up button'
                    if s.ui()['pickFor']!=a['h']: raise Redo()
            s.ff(450); return None if s.press(f'#lvl [data-fk="up{a["id"]}"]','upgrade') else 'no upgrade button'
        if t=='end':
            s.clear_skill() if s.R.random()<.5 else None
            if s.mode=='kb':
                s.key('e',200); u=s.ui()
                if not u['afk'].startswith('end'):
                    if not s.kb_to('[data-fk=end],[data-fk=endyes]'): return 'no End turn by keys'
                if s.ui()['afk']=='end': s.key('Enter',450)
                u=s.ui()
                if u['armed']=='end':
                    if u['afk']!='endyes' and not s.kb_to('[data-fk=endyes]'): return 'no way to the yes of End turn'
                    s.ff(450); s.key('Enter',450)
                return None
            if s.ui()['armed']!='end':
                if not s.press('[data-fk=end]','end'): return 'no End turn button'
            if s.ui()['armed']=='end':
                if s.R.random()<.08: s.press('[data-fk=endno]','keep playing'); s.press('[data-fk=end]','end')
                s.ff(450)
                if not s.press('[data-fk=endyes]','end yes'): return 'no yes for End turn'
            return None
        if not s.select(a['h'],d): return 'hero not selected'
        if t=='descend': return None if s.press('[data-fk=down]','descend') else 'no descend button'
        if t=='equip':
            if s.ev("()=>!document.querySelector('#find').hidden"):
                q=f'#find [data-fk="fe{a["id"]}"]'
                if s.ui()['find'] and s.ui()['find']['h']==a['h'] and s.ev('q=>{const b=document.querySelector(q);return!!b&&!b.disabled}',q) and s.R.random()<.7: s.st['equipnow']=s.st.get('equipnow',0)+1; return None if s.press(q,'equip now') else 'no Equip now'
                if s.touch or s.R.random()<.5: s.close_panel('find')
            if not s.ev("()=>document.querySelector('#bagd').open"): s.press('#bagt','open the bag')
            return None if s.press(f'#bag [data-fk="eq{a["id"]}"]','equip') else 'no Equip button'
        if t=='move':
            s.clear_skill()
            if s.mode=='kb':
                if not s.on_map(d): return 'map not focused'
                if not s.cursor_to(a['x'],a['y'],W): return 'cursor not at the hex'
                s.key(s.R.choice(['Enter',' ']),450); return None
            p=s.hexpt(a['x'],a['y'])
            if not p: return 'hex not free to click'
            if s.mode=='mouse': s.pg.mouse.move(p['x'],p['y']); s.ff(40)
            s.tap(p['x'],p['y']); return None
        if t=='skill':
            i=d['keys'].index(a['s'])+1; self_=d['tg']=='self'; cur=s.ui()['skillSel']
            if cur and cur!=a['s'] and s.R.random()<.5: s.clear_skill(); cur=None
            if self_ and cur: s.clear_skill()
            if cur!=a['s'] or self_:
                infind=s.ev("()=>!!document.activeElement.closest('.find')")
                if s.mode=='kb' and infind: s.key('Escape',200)   # an open chest keeps the keys until it is closed
                if s.mode=='kb' and s.R.random()<.7: s.key(str(i),450); s.log.append('digit')
                elif s.mode!='kb' and s.R.random()<.15 and not infind: s.key(str(i),450); s.log.append('digit')   # a shortcut beside the mouse
                elif not s.press(f'[data-fk="sk{a["s"]}"]','skill'): return 'no skill button'
            if self_: return None
            if s.ui()['skillSel']!=a['s']: return 'skill not picked'
            if s.mode=='kb':
                u=s.ui()
                if not u['onMap']:
                    if not s.kb_to('#cv'): return 'map not focused for aiming'
                    s.ff(100)
                tgt=a['y']*W+a['x']; ok=False
                if s.R.random()<.35:
                    for _ in range(14):
                        if s.ui()['cur']==tgt: ok=True; break
                        s.key('n',1600)
                if not ok and not s.cursor_to(a['x'],a['y'],W): return 'cursor not at the target'
                if s.ui()['skillSel']!=a['s']: return 'skill lost while aiming'
                s.key('Enter',450); return None
            p=s.hexpt(a['x'],a['y'])
            if not p: return 'target not free to click'
            if s.ui()['skillSel']!=a['s']: return 'skill lost before the click'
            if s.mode=='mouse':
                s.pg.mouse.move(p['x'],p['y']); s.ff(60); s.st['hovers']+=1
                q=s.ev('([x,y])=>X.pt(x,y)',[a['x'],a['y']])
                if q['top']!='cv': s.note(f'aim: after hovering, the target hex lies under {q["top"]} (skill {a["s"]})'); p=s.hexpt(a['x'],a['y'])
                if not p: return 'target covered after hover'
            s.tap(p['x'],p['y']); return None
        return 'unknown action'
    def check(s,cmp,what):
        o=s.ev('o=>X.check(o)',dict(cmp=cmp)); F=s.errs+o['f']; s.errs=[]
        for x in F: s.fail(x,what)
        for sp in o.get('sp') or []:
            k=json.dumps(sp,sort_keys=True)
            if len(s.sp_seen)<40 and k not in s.sp_seen: s.sp_seen.append(k)
        if o.get('sp'): s.st['sleepers']+=1
        return o
    # ---- things a player does on the side
    def side(s,d):
        r=s.R.random(); P=.012
        if r<P:
            before=s.ev("()=>X.canon(T.S())"); s.pg.reload(); s.ff(500); s.ev("()=>new Promise(r=>setTimeout(r,0))"); after=s.ev("()=>window.X?X.canon(T.S()):null"); s.st['reloads']+=1; s.log.append('reload')
            if after!=before:
                a,b=json.loads(before) or {},json.loads(after or '{}') or {}; ks=[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]; s.fail('reload: the run changed in '+','.join(ks)+' :: '+' | '.join('%s: %s -> %s'%(k,json.dumps(a.get(k))[:120],json.dumps(b.get(k))[:120]) for k in ks))
            s.check(False,'reload')
        elif r<2*P:
            v=s.pg.viewport_size; s.pg.set_viewport_size(dict(width=v['height'],height=v['width'])); time.sleep(.2); s.ff(500); time.sleep(.05); s.flipped=not s.flipped; s.st['flips']+=1; s.log.append('flip'); s.check(False,'flip')
        elif r<5*P and d['ph']=='play':
            fs=s.ev('()=>X.foes()')
            if not fs or s.ui()['skillSel']: return
            f=s.R.choice(fs); stay=r>=4*P
            if s.mode=='kb':
                for _ in range(s.R.randint(1,len(fs))): s.key('f',300)
                o=s.check(False,'card by F'); s.st['cards']+=1
                if not o['card']: s.fail('card: F shows no card with foes in sight',dict(foes=fs))
                if not stay: s.key('Escape',200)
                else: s.st['pins']+=1
                return
            p=s.hexpt(f['x'],f['y'])
            if not p: return
            if s.mode=='mouse':
                s.pg.mouse.move(p['x'],p['y']); s.ff(200); s.st['hovers']+=1; o=s.check(False,'hover a foe')
                if not o['card'] or f['kind'] not in json.dumps(o['card']).lower() and False: s.fail('card: hovering a foe in sight shows no card',dict(foe=f))
                if r<3*P: s.pg.mouse.move(3,3); s.ff(200); return
            was=s.ui()['pinned']==f['id']; s.tap(p['x'],p['y']); o=s.check(False,'pin a foe'); s.st['cards']+=1
            # A tap on the foe that is pinned already unpins it (hit() toggles the pin), and the next tap pins it again (2026-12-31)
            if was:
                if s.ui()['pinned'] is not None: s.fail('card: a tap on the pinned foe does not unpin it',dict(foe=f,ui=s.ui())); return
                s.tap(p['x'],p['y']); s.check(False,'pin a foe again')
            if s.ui()['pinned']!=f['id']: s.fail('card: a tap on a foe in sight does not pin it',dict(foe=f,ui=s.ui()))
            if stay: s.st['pins']+=1; s.log.append('pin')
            else: s.close_card(); s.ff(200);
        elif r<6*P and d['ph']=='play':
            n=s.R.randint(5,20); s.st['monkeys']+=1; s.log.append(f'monkey {n}')
            for _ in range(n):
                m=s.ev('()=>X.mk()'); q=s.R.random()
                if s.mode=='kb' or q<.2:
                    k=s.R.choice(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Enter',' ','Tab','Tab','Shift+Tab','Escape','f','e','n','1','2','3','4','?','Home'])
                    if k in('Enter',' ') and s.ev("()=>/^(quit|leave|rm)/.test((document.activeElement.dataset.fk||document.activeElement.id||''))"): continue
                    s.key(k,s.R.choice([20,200,500]))
                elif q<.6 and m['cv'] and m['cv']['r']-m['cv']['l']>8 and m['cv']['b']-m['cv']['t']>8: s.tap(s.R.uniform(m['cv']['l'],m['cv']['r']),s.R.uniform(m['cv']['t'],m['cv']['b']),s.R.choice([30,200,500]))
                elif m['btns']: b=s.R.choice(m['btns']); s.tap(b['x'],b['y'],s.R.choice([30,200,500]))
            s.ff(600); o=s.check(False,'monkey burst')
            if o.get('screen')=='home':   # the monkey went home: Play solo must bring the run back as it was
                before=s.ev("()=>X.canon(T.S())"); s.ff(450); s.press('#solo','back into the run'); s.ff(300); o=s.check(False,'back from home'); s.st['homes']=s.st.get('homes',0)+1; s.log.append('home and back')
                if s.ev("()=>X.canon(T.S())")!=before or o.get('screen')!='game': s.fail('home: Play solo does not bring the run back as it was (screen '+str(o.get('screen'))+')')
    def lobby(s,classes):
        pg=s.pg; pg.goto(PAGE); s.ff(300)
        if s.state:
            s.ev("st=>localStorage.setItem('hexdelve-solo',st)",s.state); pg.goto('about:blank'); pg.goto(PAGE+'#solo'); s.ff(300); return
        s.press('#solo','solo')
        for i,c in enumerate(classes):
            s.press(f'.cls[data-k={c}]','class'); s.ff(450)
            if s.R.random()<.5:
                if s.mode=='kb': s.kb_to('#hname')
                else: s.press('#hname','name')
                nm=s.R.choice(['Zq',"O'x",'<b>k</b>','Ünï 🙂','Ada','x'*24]); pg.keyboard.type(nm); s.ff(100)
                if ENGINE=='firefox': time.sleep(.15)   # Firefox scrolls the typed-in field into view a moment later, in real time: a press read before that lands where the page was (2026-12-24, bw1)
                if s.R.random()<.5: s.key('Enter',450); s.ff(1600); continue
            s.press('#addb','add'); s.ff(1600)
        o=s.check(False,'party room'); n=s.ev('()=>T.S().heroes.length')
        if n!=len(classes): s.fail(f'lobby: {n} heroes after adding {len(classes)}')
        s.press('#startb','start'); s.ff(500)
    def play(s,classes,extra=0):
        t0=time.time(); s.lobby(classes); o=s.check(False,'start'); floorsteps=0; lastfloor=(0,0); res='unfinished'; bad=0; deep=0
        while time.time()-t0<s.maxs and s.st['actions']<s.maxa:
            d=s.ev('n=>X.decide(n)',floorsteps)
            if d['ph'] in('won','lost'):
                res=d['ph']; s.st[res]+=1; break
            if d['ph']!='play': s.fail('flow: phase '+d['ph']+' in the middle of a run'); break
            if (d['floor'],0)!=lastfloor: lastfloor=(d['floor'],0); floorsteps=0
            deep=max(deep,d['floor'])
            if d.get('stuck'): s.fail('bot: no action found (dead end?)',dict(mode=d['mode'],floor=d['floor'])); break
            if not d['ok']: s.note('bot chose an action the rules refuse: '+json.dumps(d['a'])); bad+=1
            if bad>20: break
            s.trace=[]
            try: why=s.carry(d)
            except Redo: s.st['redo']+=1; s.ff(200); continue
            s.st['actions']+=1; floorsteps+=1; s.log.append([d['a'],d['mode'],d['round']]); s.st['a_'+d['a']['t']]=s.st.get('a_'+d['a']['t'],0)+1
            o=s.check(True,dict(a=d['a'],why=why,mode=d['mode'],round=d['round'],floor=d['floor'],ui=d['ui'],hero=d.get('hero')))
            if why and not any(x.startswith('state:') for x in o['f']): s.note(f'carry: {why} for {json.dumps(d["a"])} yet the state is as wanted')
            if why and any(x.startswith('state:') for x in o['f']): s.note(f'carry gave up: {why} for {json.dumps(d["a"])}')
            if o['ph'] in('won','lost'): continue
            s.side(d)
            if s.flipped and s.R.random()<.05:
                v=s.pg.viewport_size; s.pg.set_viewport_size(dict(width=v['height'],height=v['width'])); time.sleep(.2); s.ff(500); time.sleep(.05); s.flipped=False; s.check(False,'flip back')
        s.st['deep']=deep
        if res in('won','lost'):
            o=s.check(False,'end screen'); txt=s.ev("()=>document.querySelector('#ovt').textContent+' | '+document.querySelector('#ovp').textContent")
            if ('Victory' in txt)!=(res=='won'): s.fail('end screen: '+txt+' for '+res)
            if s.mode=='kb':
                if s.ui()['afk']!='ovb': s.note('end screen: focus is on '+s.ui()['afk']+', not the button'); s.kb_to('#ovb')
                s.ff(450); s.key('Enter',500)
            else: s.ff(450); s.press('#ovb','back to the party room')
            o=s.check(False,'back in the party room'); L=s.ev("()=>{const S=T.S();return{ph:S.phase,h:S.heroes.map(h=>[h.lvl,h.hp,h.mhp,Object.values(h.eq||{}).filter(Boolean).length,h.down,(h.pick||[]).length,(h.up||[]).length])}}")
            if L['ph']!='lobby' or o.get('screen')!='lobby': s.fail('flow: after the end screen the page is in '+L['ph']+' / '+str(o.get('screen')))
            elif any(h[0]!=1 or h[1]!=h[2] or h[3] or h[4] or h[5] or h[6] for h in L['h']): s.fail('party room: heroes not reset: '+json.dumps(L['h']))
            s.ff(450); s.press('#startb','new run'); s.ff(500); o=s.check(False,'new run')
            if o['ph']!='play' or o['floor']!=1: s.fail('flow: a new run does not start: '+o['ph'])
            else:
                for _ in range(extra):
                    d=s.ev('n=>X.decide(n)',0)
                    if d['ph']!='play' or d.get('stuck'): break
                    try: why=s.carry(d)
                    except Redo: continue
                    s.st['actions']+=1; s.check(True,dict(a=d['a'],why=why,new=True))
        s.ctx.close(); return dict(engine=ENGINE,resizeobserver_loop=s.quiet,name=s.name,mode=s.mode,size=f'{s.w}x{s.h}',n=s.n,seed=s.seed,res=res,secs=round(time.time()-t0),**s.st,fails=s.fails,notes=s.notes,sleeping=s.sp_seen[:12])
def party(n,seed):
    R=random.Random(seed*31+n); c=[R.choice(['rogue','warlock'])]
    while len(c)<n: c.append(R.choice(CLS))
    R.shuffle(c); return c
def one(br,name,size,mode,n,seed,maxs=300,maxa=100000):
    r=Run(br,name,size,mode,n,seed,maxs,maxa)
    try: out=r.play(party(n,seed),extra=12)
    except Exception as e:
        import traceback; out=dict(name=name,mode=mode,size=size,n=n,seed=seed,res='harness: '+repr(e)[:300],tb=traceback.format_exc()[-900:],**r.st,fails=r.fails,notes=r.notes)
        try: r.ctx.close()
        except Exception: pass
    print('RESULT',json.dumps(out),flush=True); (OUT/f'res-{name}.json').write_text(json.dumps(out))
def summary():
    T={}; keys=['actions','inputs','reloads','flips','cards','pins','monkeys','hovers','homes','a_move','a_skill','a_end','a_equip','a_pick','a_descend','equipnow']
    for f in sorted(glob.glob(str(OUT/'res-*.json'))):
        r=json.loads(pathlib.Path(f).read_text()); t=T.setdefault((r['size'],r['mode']),dict(runs=0,finished=0,won=0,lost=0,deep=0,fails=0,**{k:0 for k in keys}))
        t['runs']+=1; t['finished']+=r['res'] in('won','lost'); t['won']+=r['res']=='won'; t['lost']+=r['res']=='lost'; t['deep']=max(t['deep'],r.get('deep',0)); t['fails']+=len(r['fails'])
        for k in keys: t[k]+=r.get(k,0)
        print(r['name'],r['size'],r['mode'],r['n'],'heroes, seed',r['seed'],r['res'][:60],'floor',r.get('deep'),'actions',r['actions'],'fails',r['fails'],'notes',len(r.get('notes',[])))
    for k,t in T.items(): print(k,t)
    print('all',sum(t['runs'] for t in T.values()),'runs',sum(t['actions'] for t in T.values()),'actions',sum(t['inputs'] for t in T.values()),'inputs',sum(t['fails'] for t in T.values()),'failures')
if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else ''
    if cmd=='sum': summary(); sys.exit()
    if not(cmd=='run' and len(sys.argv)>6 or cmd=='batch' and len(sys.argv)>2): sys.exit('Usage: python3 deep.py run <name> <WxH> <mouse|touch|kb> <heroes> <seed> [max seconds] [max actions] | batch <file> | sum')
    with sync_playwright() as p:
        br=getattr(p,ENGINE).launch()   # one page at a time: pages sharing one Firefox take the window's activation from each other
        if cmd=='run': one(br,sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5]),int(sys.argv[6]),float(sys.argv[7]) if len(sys.argv)>7 else 300,int(sys.argv[8]) if len(sys.argv)>8 else 100000)
        else:
            for l in pathlib.Path(sys.argv[2]).read_text().splitlines():
                a=l.split()
                if len(a)>=6 and not l.startswith('#'): one(br,a[0],a[1],a[2],int(a[3]),int(a[4]),float(a[5]))
        br.close()

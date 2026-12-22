# What the page says about a poisoned foe that rests: staged states (stage.js), real input (mouse, touch, keys). Usage: python3 poison.py
# Prints every step of five scenes (the foe's health and effects, its card, the log and spoken lines, check failures) and writes them to out/poison-out.json, with pictures out/shot-*.png.
# Nothing passes or fails by itself, apart from the 'fails' lists (empty is good): it is for reading what a player is told
import json, os, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
import deep
OUT=deep.OUT; F=OUT/f'staged-{deep.KEY}.json'
if not F.exists():
    r=subprocess.run(['node',str(deep.HERE/'stage.js')],capture_output=True,env={**os.environ,'PAGE':str(deep.SRCFILE)})
    if r.returncode: sys.exit('stage.js failed: '+r.stderr.decode()[-600:])
    F.write_bytes(r.stdout)
ST=json.loads(F.read_text())
FOE="id=>{const S=T.S(),f=S.foes.find(x=>x.id===id);return f?{hp:f.hp,mhp:f.mhp,awake:f.awake,st:f.st,x:f.x,y:f.y,kind:f.kind,seen:T.view().has(T.L.I(f.x,f.y)),int:T.L.intentTxt(S,f),eff:T.L.effects(f)}:null}"
SNAP="id=>{const S=T.S(),f=S.foes.find(x=>x.id===id);return{mode:S.mode,round:S.round,log:S.log.slice(-6).map(l=>l.t),say:document.querySelector('#saylog').textContent,hex:document.querySelector('#sayhex').textContent,fx:S.fx.map(o=>({...o,seen:T.view().has(T.L.I(o.x,o.y))})),card:document.querySelector('#foe').hidden?'':document.querySelector('#foet').textContent+' | '+[...document.querySelector('#foeb').children].map(e=>e.textContent).join(' | '),heroes:S.heroes.map(h=>[h.name,h.hp,h.x,h.y,h.down])}}"
def end(r,shot=None,xy=None):
    """End turn by real clicks. A picture just after, while numbers float."""
    if r.ui()['armed']!='end': r.press('[data-fk=end]','end')
    if r.ui()['armed']=='end':
        r.ff(450); b=r.ev("q=>X.btn(q)",'[data-fk=endyes]'); r.pg.mouse.move(b['x'],b['y']); r.pg.mouse.click(b['x'],b['y']) if not r.touch else r.pg.touchscreen.tap(b['x'],b['y'])
    r.ff(260)
    if shot:
        p=r.ev('([x,y])=>X.pt(x,y)',xy); r.ev("()=>new Promise(q=>setTimeout(q,0))")
        if p['inside']: r.pg.screenshot(path=str(OUT/shot),clip=dict(x=max(0,p['x']-90),y=max(0,p['y']-90),width=180,height=180))
        else: r.pg.screenshot(path=str(OUT/shot))
        return p
with sync_playwright() as p:
    br=p.chromium.launch(); out={}
    for name,size,mode in[('A','1280x860','mouse'),('B','1280x860','mouse'),('B','375x667','touch'),('B2','1280x860','kb'),('C','1280x860','mouse')]:
        if name not in ST: continue
        d=ST[name]; r=deep.Run(br,'p'+name+mode,size,mode,2,7,state=json.dumps(d['S'])); r.lobby([]); x=d['x']; L=[]; key=name+'-'+mode; out[key]=L
        o=r.check(False,'staged '+name); L.append(dict(step='loaded',foe=r.ev(FOE,x),snap=r.ev(SNAP,x),fails=o['f']))
        f=r.ev(FOE,x)
        if name=='A':
            # bring the unseen foe's hex into the map box, so a number floating there would show
            r.ev('([x,y])=>X.show(x,y)',[f['x'],f['y']]); r.ff(200)
            for k in range(4):
                pt=end(r,f'shot-A-{k}.png',[f['x'],f['y']]); r.ff(400); o=r.check(False,'A round'); L.append(dict(step=f'end {k}',pt=pt,foe=r.ev(FOE,x),snap=r.ev(SNAP,x),fails=o['f']))
                if not r.ev(FOE,x): break
                r.ev('([x,y])=>X.show(x,y)',[f['x'],f['y']]); r.ff(1500)
        else:
            if mode=='mouse':
                pt=r.hexpt(f['x'],f['y']); r.pg.mouse.move(pt['x'],pt['y']); r.ff(300); o=r.check(False,'hover'); L.append(dict(step='hover',snap=r.ev(SNAP,x),fails=o['f'])); r.pg.screenshot(path=str(OUT/f'shot-{name}-hover.png'),clip=dict(x=max(0,pt['x']-140),y=max(0,pt['y']-110),width=520,height=260))
            elif mode=='touch':
                pt=r.hexpt(f['x'],f['y']); r.tap(pt['x'],pt['y']); o=r.check(False,'tap'); L.append(dict(step='tap',snap=r.ev(SNAP,x),fails=o['f'],ui=r.ui())); r.pg.screenshot(path=str(OUT/f'shot-{name}-tap.png'))
            else:
                r.kb_to('#cv'); r.ff(300); r.key('f',400); o=r.check(False,'F'); L.append(dict(step='F',snap=r.ev(SNAP,x),fails=o['f'],ui=r.ui()))
            if name=='C':
                # one step by a hero: the sleeper is in sight, so it wakes
                h=r.ev("()=>{const S=T.S(),h=S.heroes[0],P=T.L.paths(S,h);for(let i=0;i<P.d.length;i++)if(P.d[i]===1&&T.L.canEnd(S,i%T.L.W,(i/T.L.W)|0,h))return{id:h.id,x:i%T.L.W,y:(i/T.L.W)|0};return null}")
                r.press(f'.prow[data-fk="p{h["id"]}"]'); pt=r.hexpt(h['x'],h['y']); r.tap(pt['x'],pt['y']); o=r.check(False,'step'); L.append(dict(step='a step',foe=r.ev(FOE,x),snap=r.ev(SNAP,x),fails=o['f']))
            for k in range(2):
                if r.ev("()=>T.S().mode")!='combat': break
                if mode=='kb':
                    r.key('Escape',200); r.key('e',200); r.key('Enter',450)
                    if r.ui()['armed']=='end': r.kb_to('[data-fk=endyes]'); r.ff(450); r.key('Enter',450)
                else: end(r)
                r.ff(600); o=r.check(False,'end'); L.append(dict(step=f'end {k}',foe=r.ev(FOE,x),snap=r.ev(SNAP,x),fails=o['f']))
        L.append(dict(step='errors',fails=r.fails,notes=r.notes)); r.ctx.close()
    br.close(); (OUT/'poison-out.json').write_text(json.dumps(out,indent=1))
    for k,L in out.items():
        print('=====',k)
        for e in L: print(json.dumps(e)[:1500])

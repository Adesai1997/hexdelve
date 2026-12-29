// Level-up choices. Usage: node tests/upgrades.js   (exits non-zero on the first failure)
const assert=require('assert');const L=require('./logic.js');const {W,H,I}=L;
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)};
const CLS=Object.keys(L.CL),UPS=Object.keys(L.UP),FLATS=['mhp','pow','arm','mv'];
const refuse=(S,uid,a,m)=>{const b=JSON.stringify(S);assert.strictEqual(L.apply(S,uid,a),false,m||JSON.stringify(a));assert.strictEqual(JSON.stringify(S),b,'state changed by '+(m||JSON.stringify(a)))};
// An empty floor 1 with everyone at the stairs. owners: one letter a hero
function game(clss,seed,owners){const S=L.newState('t','a');clss.forEach((c,i)=>assert(L.apply(S,(owners||'a')[i]||'a',{t:'add',cls:c,name:'H'+i})));assert(L.apply(S,'a',{t:'start'}));S.seed=S.lseed=S.useed=seed;L.populate(S);S.heroes.forEach((h,i)=>h.id='h'+i);calm(S);return S}
function calm(S){S.foes=[];S.mode='explore';S.round=0;S.ready={};S.seen='1'.repeat(W*H)}
function down(S){const s=S.loot.find(l=>l.k==='stairs'),h=S.heroes[0];h.x=s.x;h.y=s.y;assert(L.apply(S,h.owner,{t:'descend',h:h.id}));calm(S)}
// A fight in an open room: the first hero in the middle
function ring(cls,seed,kinds){const S=game([cls,'knight'],seed||9),m=L.mapOf(S),rm=m.rooms.find(r=>r.r===3&&r.cells.length>30)||m.rooms[0],c=rm.cells;S.loot=[];S.heroes.forEach((h,i)=>{[h.x,h.y]=c[i];h.ap=3;h.mp=h.mv});S.mode='combat';S.round=1;
  S.foes=(kinds||['goblin','brute','archer']).map((kind,i)=>({id:'f'+i,kind,x:c[i+2][0],y:c[i+2][1],hp:90,mhp:90,dmg:3,arm:i,awake:true,g:1,st:{}}));return S}

test('every upgrade points at something real, at least three per class and five general ones',()=>{for(const u of UPS){const U=L.UP[u];assert(U.n&&!!U.st!==!!U.sk);if(U.st)for(const k in U.st)assert(L.ST[k]&&U.st[k]>0);else{assert(L.CL[U.cls].sk.includes(U.sk));for(const k in U.add)assert(Number.isFinite(L.SK[U.sk][k]),u+' '+k)}}
  for(const c of CLS)assert(UPS.filter(u=>L.UP[u].cls===c).length>=3);assert(UPS.filter(u=>!L.UP[u].cls).length>=5);assert.strictEqual(new Set(UPS.map(u=>L.UP[u].n)).size,UPS.length)});
test('offers: three different ones that suit the hero, one for the class and one general, the same on every client',()=>{const seen=new Set();for(let s=1;s<=400;s++){const A=game(CLS,s*77),B=plain(A);down(A);const b=B.loot.find(l=>l.k==='stairs');[B.heroes[0].x,B.heroes[0].y]=[b.x,b.y];assert(L.apply(B,'a',{t:'descend',h:'h0'}));same(A.heroes.map(h=>h.pick),B.heroes.map(h=>h.pick));
    for(const h of A.heroes){assert.strictEqual(h.lvl,2);assert.strictEqual(h.mhp,L.CL[h.cls].hp+L.LVHP);assert.strictEqual(h.pow,L.CL[h.cls].pow);assert.strictEqual(h.pick.length,3);assert.strictEqual(new Set(h.pick).size,3);h.pick.forEach(u=>{seen.add(u);assert(L.upHas(h,u));assert(!/undefined|NaN/.test(L.upTxt(h,u)+L.upGain(u)))});assert(h.pick.some(u=>L.UP[u].cls)&&h.pick.some(u=>!L.UP[u].cls))}}
  assert.strictEqual(seen.size,UPS.length,'every upgrade turns up')});
test('each upgrade changes what it says and nothing else',()=>{for(const u of UPS)for(const c of CLS){if(L.UP[u].cls&&L.UP[u].cls!==c)continue;const S=game([c],5),h=S.heroes[0];h.lvl=2;h.hp=10;h.pick=[u];const a=plain(h),U=L.UP[u],before=L.CL[c].sk.map(k=>plain(L.skOf(h,k))),was=L.CL[c].sk.map(k=>L.skTxt(h,k)),g=k=>L.gear(h,k),gs=Object.keys(L.ST).filter(k=>L.ST[k].all),g0=gs.map(g),diff=L.upDiff(h,u);
    assert(L.apply(S,'a',{t:'pick',h:'h0',id:u}));same(h.up,[u]);same(h.pick,[]);const st=U.st||{};
    same(h,{...a,up:[u],pick:[],hp:10+(st.mhp||0),...Object.fromEntries(FLATS.map(k=>[k,a[k]+(st[k]||0)]))});gs.forEach((k,i)=>assert.strictEqual(g(k),g0[i]+(st[k]||0)));
    L.CL[c].sk.forEach((k,i)=>{const want={...before[i]};if(U.sk===k)for(const x in U.add)want[x]+=U.add[x];same(L.skOf(h,k),want);if(U.sk===k)assert.notStrictEqual(L.skTxt(h,k),was[i],'the description shows it')});
    diff.forEach(([n,x,y])=>assert(x!==y&&L.upTxt(a,u).includes(`${x}${n==='crit chance'||n==='lifesteal'?'%':''} to ${y}`),L.upTxt(a,u)));
    assert(S.log.some(l=>l.t.includes(U.n)))}});
test('an upgrade says its units: hexes, rounds, a turn, turns',()=>{const unit={aoe:' hexes',cd:' rounds',poison:' a turn',vuln:' turns'};let n=0;
  for(const u of UPS){const U=L.UP[u];if(!U.sk)continue;const h=L.mkHero('a','x',U.cls),t=L.upTxt(h,u);Object.keys(U.add).forEach((k,i)=>{if(!unit[k]||U.sk==='nova')return;const [,a,b,x]=L.upDiff(h,u)[i];assert.strictEqual(x,unit[k],u+' '+k);assert(t.includes(`${a} to ${b}${b===1?x.replace(/s$/,''):x}`),t);n++})}
  assert(n>=8,'units checked: '+n)});
test('double, foreign and hostile picks are refused and change nothing',()=>{const S=game(['knight','mage'],31,'ab');down(S);const h=S.heroes[0],id=h.pick[0],not=UPS.find(u=>!h.pick.includes(u)&&L.upHas(h,u));
  for(const b of['__proto__','constructor','',null,undefined,0,{},[],[id],not,'fireball','blaze']){refuse(S,'a',{t:'pick',h:'h0',id:b});refuse(S,'a',{t:'pick',h:b,id})}refuse(S,'a',{t:'pick'});refuse(S,'b',{t:'pick',h:'h0',id});refuse(S,'a',{t:'pick',h:'h1',id:S.heroes[1].pick[0]});refuse(S,'stranger',{t:'pick',h:'h0',id});
  S.mode='combat';refuse(S,'a',{t:'pick',h:'h0',id},'in a fight');S.mode='explore';S.phase='lost';refuse(S,'a',{t:'pick',h:'h0',id},'after the run');S.phase='play';const at=[h.x,h.y];
  assert(L.apply(S,'a',{t:'pick',h:'h0',id}));refuse(S,'a',{t:'pick',h:'h0',id},'twice');same([h.x,h.y],at);assert.strictEqual(S.heroes[1].pick.length,3,'the other hero still chooses')});
// A body with no free floor stays down after a fight, choice and all. Taking it then would heal a hero who is still down
test('a fallen hero chooses once back on their feet',()=>{const S=game(['knight','mage'],31,'ab');down(S);const h=S.heroes[0],id=h.pick[0];Object.assign(h,{down:true,hp:0});
  refuse(S,'a',{t:'pick',h:'h0',id},'while down');Object.assign(h,{down:false,hp:5});assert(L.apply(S,'a',{t:'pick',h:'h0',id}));same(h.up,[id])});
test('an open choice stops nobody, waits through a fight, and lines up across floors',()=>{const S=game(['knight','mage'],31,'ab');down(S);const m=S.heroes[1],first=plain(m.pick);assert(m.due===0);
  // b has left. a walks, and goes down again without them
  const P=L.paths(S,S.heroes[0]),k=P.d.findIndex((d,i)=>d===2&&L.canEnd(S,i%W,i/W|0,S.heroes[0]));assert(L.apply(S,'a',{t:'move',h:'h0',x:k%W,y:k/W|0}));calm(S);down(S);assert.strictEqual(S.floor,3);same(m.pick,first,'the offer stays as it was');assert.strictEqual(m.due,1);assert.strictEqual(S.heroes[0].due,1);assert.strictEqual(m.lvl,3);
  same(L.loadState(plain(S)),S);const u=m.pick[0];assert(L.apply(S,'b',{t:'pick',h:'h1',id:u}));assert.strictEqual(m.due,0);assert.strictEqual(m.pick.length,3);if(L.UP[u].cls)assert(!m.pick.includes(u));assert(L.apply(S,'b',{t:'pick',h:'h1',id:m.pick[1]}));assert.strictEqual(m.up.length,2);same(m.pick,[]);refuse(S,'b',{t:'pick',h:'h1',id:m.up[1]});
  S.phase='lost';assert(L.apply(S,'a',{t:'lobby'})&&L.apply(S,'a',{t:'start'}));S.heroes.forEach(h=>same([h.up,h.pick,h.due,h.mhp],[[],[],0,L.CL[h.cls].hp],'a new run starts bare'))});
test('a choice that would do nothing is not offered',()=>{let n=0;for(let s=1;s<200;s++){const S=game(['rogue'],s*13),h=S.heroes[0];L.wear(h,'trinket',{id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{cdr:1}});down(S);assert(!h.pick.includes('step'),'Shadowstep is at once a round already');n+=h.pick.length}assert(n===199*3)});
test('old saves: no upgrades, and the stats they have stay',()=>{const S=game(['knight','mage'],44);S.floor=2;S.heroes.forEach(h=>{h.lvl=2;h.mhp+=5;h.pow++});const o=plain(S);for(const h of o.heroes){delete h.up;delete h.pick;delete h.due}const T=L.loadState(o);assert(T);
  T.heroes.forEach((h,i)=>{same([h.up,h.pick,h.due],[[],[],0]);same([h.mhp,h.pow,h.hp,h.lvl],[S.heroes[i].mhp,S.heroes[i].pow,S.heroes[i].hp,2])});same(L.migrate(T),T);down(T);assert.strictEqual(T.heroes[0].mhp,38+5+L.LVHP);assert.strictEqual(T.heroes[0].pow,3);assert.strictEqual(T.heroes[0].pick.length,3);
  for(const bad of[null,7,'tough',{},[null],['__proto__'],['constructor'],[{}],['blaze']]){const x=plain(S);Object.assign(x.heroes[0],{up:bad,pick:bad,due:bad});const y=L.loadState(x);assert(y);same([y.heroes[0].up,y.heroes[0].pick],[[],[]]);assert(Number.isInteger(y.heroes[0].due))}
  // a page from before upgrades starts the next run without clearing them
  const x=plain(S);Object.assign(x.heroes[0],{lvl:1,up:['bash'],pick:['tough'],due:1});same(L.loadState(x).heroes[0].up,[]);const y=plain(S);y.heroes[0].up=['bash'];same(L.loadState(y).heroes[0].up,['bash'])});
test('what the page foretells holds with every upgrade: damage, area, range, sight, cooldown',()=>{let n=0,areas=0;for(const u of UPS)for(const c of CLS){if(L.UP[u].cls&&L.UP[u].cls!==c)continue;for(let s=1;s<=6;s++)for(const id of L.CL[c].sk){const S=ring(c,s*101),h=S.heroes[0];h.up=[u];h.hp=5;for(const k in L.UP[u].st||{})if(L.FLAT.includes(k))h[k]+=L.UP[u].st[k];const sk=L.skOf(h,id);
    const cells=L.cellsWithin(h.x,h.y,12).filter(([x,y])=>L.validTarget(S,h,id,x,y));assert(cells.every(([x,y])=>L.hd(x,y,h.x,h.y)<=(sk.tg==='self'?0:L.skRange(h,sk))));const v=L.vis(S);if(sk.tg!=='self')cells.forEach(([x,y])=>assert(v.has(I(x,y))));if(!cells.length)continue;
    const [x,y]=cells[(s*7)%cells.length],cx=sk.tg==='self'?h.x:x,cy=sk.tg==='self'?h.y:y,T=plain(S),hit=sk.aoe&&!sk.ally?S.foes.filter(f=>L.hd(f.x,f.y,cx,cy)<=sk.aoe):sk.tg==='foe'?[L.foeAt(S,x,y)]:[];
    assert(L.apply(T,'a',{t:'skill',h:'h0',s:id,x,y}));assert.strictEqual(T.heroes[0].cd[id]||0,L.cool(h,sk));assert(!sk.cd||L.skTxt(h,id).includes(L.cool(h,sk)>1?`Cooldown ${L.cool(h,sk)} `:'Once a round'));
    S.foes.forEach((f,i)=>{const d=f.hp-T.foes[i].hp,p=L.preview(S,h,id,f);if(!hit.includes(f)||!sk.dmg)return assert.strictEqual(d,0);n++;const crit=T.fx.some(q=>q.x===f.x&&q.y===f.y&&q.s==='crit');assert.strictEqual(d,crit?p.max:p.d);assert(L.previewTxt(S,h,id,f).includes(`${p.d} damage`));if(sk.aoe)areas++;if(sk.poison)assert.strictEqual(T.foes[i].st.pd,sk.poison)})}}
  console.log(`    ${n} hits, ${areas} in areas`);assert(n>300&&areas>50)});
test('a foe asleep round the corner wakes when a wide area hits it',()=>{const S=ring('mage',303,['goblin','goblin']);const f=S.foes[1];f.awake=false;f.g=2;S.heroes[0].up=['blaze'];const g=S.foes[0];assert(L.hd(f.x,f.y,g.x,g.y)<=2);assert(L.apply(S,'a',{t:'skill',h:'h0',s:'fireball',x:g.x,y:g.y}));assert(f.hp<90&&f.awake)});
test('a sleeper killed by a wide area still wakes its group',()=>{const S=ring('mage',303,['goblin','goblin','brute']);const [g,f,o]=S.foes;f.awake=o.awake=false;f.g=o.g=2;f.hp=1;S.heroes[0].up=['blaze'];assert(L.hd(f.x,f.y,g.x,g.y)<=2);assert(L.apply(S,'a',{t:'skill',h:'h0',s:'fireball',x:g.x,y:g.y}));assert(!S.foes.includes(f)&&o.awake&&S.mode==='combat')});
test('a run started by a tab on an older page drops the upgrades of the last one',()=>{const S=game(['knight'],12);S.heroes[0].lvl=3;S.heroes[0].up=['tough'];const T=L.loadState(plain(S));same(T.heroes[0].up,['tough']);const x=plain(S);x.seed=x.lseed=999;const y=L.loadState(x);same([y.heroes[0].up,y.heroes[0].mhp],[[],S.heroes[0].mhp]);same(L.migrate(y),y)});
test('a class upgrade counts once: a second copy in a save, or one already taken on offer, is dropped on load and refused when picked',()=>{const n=h=>h.up.length+h.due+(h.pick.length?1:0),load=(lvl,up,pick,due)=>{const S=game(['mage'],21),x=plain(S);Object.assign(x.heroes[0],{lvl,up,pick,due});const T=L.loadState(x);assert(T);same(L.migrate(T),T,'idempotent');return T};
  let T=load(3,['bolt','bolt'],[],0),h=T.heroes[0];same(h.up,['bolt']);assert.strictEqual(L.skOf(h,'bolt').dmg,L.SK.bolt.dmg+3,'counted once');assert.strictEqual(h.due,1,'the dropped copy is a choice in line');assert.strictEqual(n(h),2);
  down(T);assert.strictEqual(h.pick.length,3);assert(!h.pick.includes('bolt'));assert.strictEqual(h.due,1);assert(L.apply(T,'a',{t:'pick',h:'h0',id:h.pick[0]}));assert.strictEqual(h.pick.length,3,'and comes up next');assert.strictEqual(h.due,0);
  h=load(3,['tough','tough'],[],0).heroes[0];same(h.up,['tough','tough'],'general upgrades may repeat');assert.strictEqual(h.due,0);
  h=load(6,['blaze','tough','blaze','bolt'],['tough'],0).heroes[0];same(h.up,['blaze','tough','bolt']);same([h.pick,h.due,n(h)],[['tough'],1,5]);
  h=load(3,['blaze'],['blaze','tough','power'],0).heroes[0];same([h.up,h.pick,h.due],[['blaze'],['tough','power'],0]);
  h=load(3,['blaze'],['blaze'],0).heroes[0];same([h.up,h.pick,h.due,n(h)],[['blaze'],[],1,2],'an offer left empty is a choice in line');
  h=load(2,['bolt','bolt'],[],0).heroes[0];same([h.up,h.pick,h.due],[[],[],0],'more choices than levels, counted as found: a run an older tab began');
  // In play, odd data can still put a taken class upgrade on offer
  const S=game(['mage','knight'],21,'ab');Object.assign(S.heroes[0],{lvl:3,up:['blaze'],pick:['blaze','tough','power']});refuse(S,'a',{t:'pick',h:'h0',id:'blaze'});refuse(S,'a',{t:'pick',h:'h0',id:'blaze',of:'blaze,tough,power'});
  assert(L.apply(S,'a',{t:'pick',h:'h0',id:'tough'}));same(S.heroes[0].up,['blaze','tough']);assert.strictEqual(L.skOf(S.heroes[0],'fireball').aoe,L.SK.fireball.aoe+1)});
test('a choice on offer counts as a level on load: one upgrade taken and one on offer is one too many at level 2, and fits at level 3',()=>{const load=lvl=>{const x=plain(game(['mage'],21));Object.assign(x.heroes[0],{lvl,up:['tough'],pick:['tough','power'],due:0});return L.loadState(x).heroes[0]};
  let h=load(2);same([h.up,h.pick,h.due],[[],[],0]);h=load(3);same([h.up,h.pick,h.due],[['tough'],['tough','power'],0])});
test('a general upgrade’s text starts with its first stat, capitalised once',()=>{let n=0;for(const u of UPS){if(L.UP[u].cls)continue;const t=L.upTxt(L.mkHero('a','x','knight'),u),s=L.upDiff(L.mkHero('a','x','knight'),u)[0][0];assert(t.startsWith(s[0].toUpperCase()+s.slice(1)+' '),t);n++}assert(n>=5,'general upgrades: '+n)});
test('a skill upgrade’s two texts name each number it changes in words, and the list of those taken signs it the way it goes: + up, - down',()=>{let n=0;
  for(const u of UPS){const U=L.UP[u];if(!U.sk)continue;const h=L.mkHero('a','x',U.cls),name=L.SK[U.sk].n,diff=L.upDiff(h,u),t=L.upTxt(h,u),g=L.upGain(u);
    assert(t.startsWith(name+': ')&&t.endsWith('.'),t);const parts=t.slice(name.length+2,-1).split(', ');assert.strictEqual(parts.length,diff.length,t);
    diff.forEach(([w,a,b],i)=>{assert(typeof w==='string'&&/^[a-z][a-z ]*$/.test(w),u+': '+w);assert(parts[i].startsWith(`${w} ${a} to ${b}`),t)});
    assert(g.startsWith(name+' ')&&g.endsWith('.'),g);const said=g.slice(name.length+1,-1).split(', ');assert.strictEqual(said.length,diff.length,g);
    diff.forEach(([,a,b],i)=>{const m=/^([+-])\d+ [a-z ]+$/.exec(said[i]);assert(m,g);assert.strictEqual(m[1],b>a?'+':'-',g);n++})}
  assert(n>=30,'numbers checked: '+n)});
test('a skill that reaches one hex says it hits an adjacent foe, and once it reaches further, how far',()=>{const seen={near:0,far:0};for(const c of CLS)for(const u of['',...UPS.filter(u=>L.UP[u].sk&&L.UP[u].cls===c)])for(const id of L.CL[c].sk){if(!L.SK[id].d.includes('{near}'))continue;
  const h=L.mkHero('a','x',c);if(u)h.up=[u];const t=L.skTxt(h,id),r=L.skRange(h,L.skOf(h,id));assert(r===1?t.includes('an adjacent foe')&&!/within/.test(t):t.includes('a foe within '+r),`${c} ${u} ${id}: ${t}`);seen[r===1?'near':'far']++}
  assert(seen.near&&seen.far,JSON.stringify(seen))});
console.log('PASS: level-up choices');

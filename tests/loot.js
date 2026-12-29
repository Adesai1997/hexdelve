// Loot rules test. Usage: node tests/loot.js   (exits non-zero on the first failure)
const assert=require('assert');const L=require('./logic.js');const {W,I}=L;
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)};
const CLS=Object.keys(L.CL),KEYS=Object.keys(L.ST);
// A running game: everything lit, no foes unless asked for, heroes h0.. owned by p0, p1, p0...
function game(clss,seed){const S=L.newState('t','p0');clss.forEach((c,i)=>L.apply(S,'p'+(i%2),{t:'add',cls:c,name:'H'+i}));assert(L.apply(S,'p0',{t:'start'}));if(seed!=null)S.seed=seed;
  S.foes=[];S.mode='explore';S.round=0;S.seen='1'.repeat(W*L.H);S.heroes.forEach((h,i)=>{h.id='h'+i;const c=L.mapOf(S).rooms[0].cells[i];h.x=c[0];h.y=c[1]});S.loot=[];S.traps=[];S.vault=S.haven=-1;return S}
const foe=(S,x,y,o)=>{S.foes.push({id:'f'+S.foes.length,kind:'brute',x,y,hp:60,mhp:60,dmg:1,arm:0,awake:true,g:1,st:{},...o});S.mode='combat';S.round=1;S.heroes.forEach(h=>{h.ap=2;h.mp=h.mv})};
const item=(id,slot,st,o)=>({id,slot,base:'Thing',rar:0,ilvl:1,n:'Thing '+id,af:[],st,...o});
const stats=h=>L.FLAT.map(k=>h[k]).concat(h.hp);
const refuse=(S,uid,a,m)=>{const b=JSON.stringify(S);assert.strictEqual(L.apply(S,uid,a),false,m||JSON.stringify(a));assert.strictEqual(JSON.stringify(S),b,'state changed by '+(m||JSON.stringify(a)))};

test('same seed, same item',()=>{for(let s=0;s<500;s++)same(L.genItem(L.rng(s),1+s%10,{id:'a'}),L.genItem(L.rng(s),1+s%10,{id:'a'}))});
test('20,000 items respect slots, caps, affixes and JSON',()=>{const names=new Set();for(let s=0;s<20000;s++){const lv=1+s%10,it=L.genItem(L.rng(s*7+1),lv,{id:'i'+s,q:s%3});names.add(it.n);
    same(it,JSON.parse(JSON.stringify(it)));assert(L.SLOTS.includes(it.slot));assert(it.rar>=0&&it.rar<=3&&it.ilvl===lv&&it.base&&it.n);assert(it.n.length<=60,it.n);assert(!/undefined|NaN/.test(it.n+L.itemTxt(it)));
    assert.strictEqual(it.slot==='weapon',!!it.w);if(it.w){assert(L.WF[it.w]);assert(it.st.pow>=1)}
    assert.strictEqual(it.af.length,it.rar);assert.strictEqual(new Set(it.af).size,it.af.length);it.af.forEach(a=>assert(L.AF[a]&&it.st[a]>0));
    const ks=Object.keys(it.st);assert(ks.length>0);ks.forEach(k=>assert(KEYS.includes(k)&&Number.isInteger(it.st[k])&&it.st[k]>0&&it.st[k]<=L.ST[k].cap,it.n+' '+k));
    if(it.st.rng)assert(['bow','staff'].includes(it.w))}assert(names.size>1500,'variety '+names.size)});
test('no item shows more of a stat than a hero can count from gear',()=>{for(let s=0;s<20000;s++){const it=L.genItem(L.rng(s*7+3),1+s%10,{id:'i'+s,min:s%4});for(const k in it.st)if(L.ST[k].all)assert(it.st[k]<=L.ST[k].all,it.n+' '+k)}});
test('a rare item is named for both its affixes: the first before the base, the second after',()=>{let n=0;for(let s=0;s<4000;s++){const it=L.genItem(L.rng(s*11+5),1+s%10,{id:'i'+s,min:2});if(it.rar!==2)continue;n++;const [a,b]=it.af;
  assert(L.AF[a].p.some(p=>L.AF[b].s.some(x=>it.n===`${p} ${it.base} ${x}`)),it.n)}assert(n>1000,'rare items '+n)});
test('a magic item is named for its one affix, before the base or after it',()=>{let n=0;for(let s=0;s<4000;s++){const it=L.genItem(L.rng(s*13+7),1+s%10,{id:'i'+s,min:1});if(it.rar!==1)continue;n++;const [a]=it.af;
  assert(L.AF[a].p.some(p=>it.n===`${p} ${it.base}`)||L.AF[a].s.some(x=>it.n===`${it.base} ${x}`),it.n)}assert(n>1000,'magic items '+n)});
test('odd options still give a valid item',()=>{for(const o of[undefined,null,{slot:'__proto__'},{cls:'nobody'},{min:99},{q:-5},{q:99}]){const it=L.genItem(L.rng(3),NaN,o);assert(L.SLOTS.includes(it.slot)&&it.ilvl===1&&L.RAR[it.rar])}});
test('common weapons stay near +1 power, deeper floors roll better',()=>{const share=[];for(let f=1;f<=3;f++){let hi=0;for(let s=0;s<6000;s++){const it=L.genItem(L.rng(s*13+f),f);if(it.rar>1)hi++;if(it.w&&!it.rar)assert(it.st.pow<=1+(f>2))}share.push(hi/6000)}console.log('    rare or better by floor:',share.map(x=>(x*100).toFixed(0)+'%').join(', '));assert(share[0]<share[1]&&share[1]<share[2]&&share[0]<.2)});
test('options: class, slot and lowest rarity',()=>{for(let s=0;s<600;s++){const c=CLS[s%6],it=L.genItem(L.rng(s),2,{cls:c,slot:'weapon',min:2});assert(it.rar>=2&&L.canUse({cls:c},it))}});

test('equip, unequip and swap reverse exactly, and never heal or kill',()=>{const R=L.rng(11);for(let s=0;s<400;s++){const S=game([CLS[s%6]]),h=S.heroes[0],b=stats(h),e=plain(h.eq);const mk=(id,slot)=>L.genItem(R,1+s%10,{id,slot,cls:h.cls});
    const slot=L.SLOTS[s%3];S.bag=[mk('a',slot),mk('b',slot)];const a=plain(S.bag[0]);
    assert(L.apply(S,'p0',{t:'equip',h:'h0',id:'a'}));same(h.eq[slot],a);assert(L.apply(S,'p0',{t:'unequip',h:'h0',slot}));same(stats(h),b);same(h.eq,e);assert.strictEqual(S.bag.length,2);
    h.hp=1+Math.floor(R()*h.mhp);let hp=h.hp;for(let k=0;k<20;k++){if(R()<.7)L.apply(S,'p0',{t:'equip',h:'h0',id:R()<.5?'a':'b'});else L.apply(S,'p0',{t:'unequip',h:'h0',slot});assert(h.hp<=hp&&h.hp>=1&&h.hp<=h.mhp);hp=h.hp}
    L.apply(S,'p0',{t:'unequip',h:'h0',slot});same(stats(h).slice(0,4),b.slice(0,4));assert.strictEqual(S.bag.length,2)}});
test('weapons only fit their classes',()=>{for(const c of CLS)for(const w in L.WF){const S=game([c]);S.bag=[item('a','weapon',{pow:1},{w})];const a={t:'equip',h:'h0',id:'a'};if(L.WF[w].cls.includes(c))assert(L.apply(S,'p0',a));else refuse(S,'p0',a)}});
test('chest: worn when it fits an empty slot, else bagged; big parties can get two',()=>{let worn=0,bagged=0,two=0;for(let s=1;s<400;s++){const S=game(s%2?['rogue']:CLS,s),h=S.heroes[0],m=L.mapOf(S),c=m.rooms[0].cells[6];S.loot=[{k:'chest',x:c[0],y:c[1]}];
    assert(L.apply(S,'p0',{t:'move',h:'h0',x:c[0],y:c[1]}));const f=S.found;assert(f&&f.h==='h0'&&f.items.length>0&&S.loot[0].used);if(s%2)assert.strictEqual(f.items.length,1);if(f.items.length===2)two++;
    for(const it of f.items){const on=!!h.eq[it.slot]&&h.eq[it.slot].id===it.id;assert.strictEqual(on,f.eq.includes(it.id));assert(on||S.bag.some(b=>b.id===it.id));on?worn++:bagged++;if(!on)assert(h.eq[it.slot]||!L.canUse(h,it))}}assert(worn&&bagged&&two)});
test('a full bag drops the least valuable item and says so',()=>{const S=game(['knight']);for(let i=0;i<L.BAG;i++)S.bag.push(item('b'+i,'armor',{arm:2}));S.bag[4].st={mhp:1};const it=L.dropLoot(S,0,0,{min:2});assert(it.rar>=2);assert.strictEqual(S.bag.length,L.BAG);assert(!S.bag.some(b=>b.id==='b4')&&S.log.some(l=>/bag is full/.test(l.t)));
  S.heroes[0].eq.armor=item('x','armor',{arm:1});refuse(S,'p0',{t:'unequip',h:'h0',slot:'armor'},'unequip into a full bag')});
test('a chest into a full bag: its line never puts in the bag what was left behind, and an older item pushed out is named after it',()=>{
  const open=low=>{const S=game(['knight'],7),h=S.heroes[0];for(const s of L.SLOTS)h.eq[s]=item('w'+s,s,{arm:1},s==='weapon'?{w:'blade'}:{});for(let i=0;i<L.BAG;i++)S.bag.push(item('b'+i,'armor',{pow:50}));if(low)S.bag[4].st={mhp:1};
    const c=L.mapOf(S).rooms[0].cells[6];S.loot=[{k:'chest',x:c[0],y:c[1]}];assert(L.apply(S,'p0',{t:'move',h:'h0',x:c[0],y:c[1]}));const it=S.found.items[0],t=S.log.map(l=>l.t),i=t.findIndex(x=>x.startsWith('H0 opens a chest: '+it.n));assert(i>=0&&S.found.items.length===1);assert.strictEqual(S.bag.length,L.BAG);return{S,it,t,i}};
  let {S,it,t,i}=open(false);assert(t[i].endsWith('. The bag is full, so it is left behind.'),t[i]);assert(!t.some(x=>/It goes in the bag/.test(x)));assert(!S.bag.some(b=>b.id===it.id));same(S.found.lost,[it.id]);assert.strictEqual(t.filter(x=>x.includes(it.n)).length,1,'one line for it');
  ({S,it,t,i}=open(true));assert(t[i].endsWith('. It goes in the bag.'),t[i]);assert.strictEqual(t[i+1],'The bag is full. Thing b4 is left behind.');assert(S.bag.some(b=>b.id===it.id)&&!S.bag.some(b=>b.id==='b4'));same(S.found.lost,[])});
test('any item in the bag can be left behind, the first one too',()=>{const S=game(['knight']);S.bag=[item('a','armor',{arm:1}),item('b','trinket',{crit:5})];
  assert(L.apply(S,'p0',{t:'drop',id:'a'}));same(S.bag.map(b=>b.id),['b']);assert.strictEqual(S.log[S.log.length-1].t,'Thing a is left behind.');assert(L.apply(S,'p0',{t:'drop',id:'b'}));same(S.bag,[])});
test('foes sometimes drop loot into the bag',()=>{let n=0;for(let s=0;s<600;s++){const S=game(['knight'],s+1),h=S.heroes[0],c=L.mapOf(S).rooms[0].cells[1];foe(S,c[0],c[1],{hp:1});assert(L.apply(S,'p0',{t:'skill',h:'h0',s:'strike',x:c[0],y:c[1]}));n+=S.bag.length}assert(n>10&&n<80,'drops '+n)});

// combat effects
const duel=(cls,eq,o)=>{const S=game([cls],5),h=S.heroes[0],c=L.mapOf(S).rooms[0].cells[1];for(const s in eq)L.wear(h,s,eq[s]);foe(S,c[0],c[1],o);return{S,h,f:S.foes[0],hit:s=>L.apply(S,'p0',{t:'skill',h:'h0',s,x:c[0],y:c[1]})}};
test('crit doubles and is capped, lifesteal heals, poison never weakens, cooldowns stay at 1 or more',()=>{
  let cr=0;for(let i=0;i<400;i++){const d=duel('rogue',{weapon:item('a','weapon',{crit:30},{w:'dagger'}),trinket:item('b','trinket',{crit:30}),armor:item('c','armor',{crit:30})});assert.strictEqual(L.gear(d.h,'crit'),L.ST.crit.all);d.S.rc=i;assert(d.hit('stab'));const n=60-d.f.hp;assert(n===10||n===20);if(n===20){cr++;assert(d.S.fx.some(f=>f.s==='crit'))}}assert(cr>150&&cr<250,'crits '+cr);
  let d=duel('knight',{trinket:item('a','trinket',{leech:20})});d.h.hp=10;d.hit('strike');assert([11,12].includes(d.h.hp),'1.4 points of lifesteal');
  d=duel('rogue',{weapon:item('a','weapon',{poison:1},{w:'dagger'})},{st:{poison:2,pd:3}});d.hit('stab');same(d.f.st,{poison:3,pd:3});
  d=duel('rogue',{weapon:item('a','weapon',{poison:3},{w:'dagger'})});d.hit('stab');same(d.f.st,{poison:3,pd:3});
  d=duel('cleric',{trinket:item('a','trinket',{cdr:1})});d.h.hp=5;assert(L.apply(d.S,'p0',{t:'skill',h:'h0',s:'mend',x:d.h.x,y:d.h.y}));assert.strictEqual(d.h.cd.mend,1);
  d=duel('knight',{trinket:item('a','trinket',{cdr:1})});d.hit('bash');assert.strictEqual(d.h.cd.bash,2)});
test('lifesteal heals only from damage dealt: a skill that hurts nobody heals nothing',()=>{for(let i=0;i<40;i++){const d=duel('knight',{trinket:item('a','trinket',{leech:20})});d.h.hp=10;d.S.rc=i;
  assert(L.apply(d.S,'p0',{t:'skill',h:'h0',s:'hold',x:d.h.x,y:d.h.y}));assert.strictEqual(d.h.hp,10,'Hold the line, roll '+i)}});
test('lifesteal at full health shows no heal and uses up no roll',()=>{for(let i=0;i<20;i++){const a=duel('knight',{trinket:item('a','trinket',{leech:20})}),b=duel('knight',{});a.S.rc=b.S.rc=i;assert(a.hit('strike')&&b.hit('strike'));
  assert.strictEqual(a.h.hp,a.h.mhp);assert(!a.S.fx.some(f=>f.x===a.h.x&&f.y===a.h.y&&f.s.startsWith('+')),'a heal number over a hero at full health');assert.strictEqual(a.S.rc,b.S.rc,'roll '+i)}});
test('range gear stretches far attacks only, and the foe is in sight',()=>{let hit=0;for(let seed=1;seed<30;seed++){const S=game(['ranger'],seed),h=S.heroes[0],m=L.mapOf(S);assert.strictEqual(L.skRange(h,L.SK.shot),6);L.wear(h,'weapon',item('a','weapon',{rng:1},{w:'bow'}));assert.strictEqual(L.skRange(h,L.SK.shot),7);assert.strictEqual(L.sight(h),7);assert.strictEqual(L.skRange(h,L.SK.revive),1);assert.strictEqual(L.skRange(h,L.SK.mend),4);
  for(let y=0;y<L.H;y++)for(let x=0;x<W;x++)if(m.t[I(x,y)]&&L.hd(h.x,h.y,x,y)===7){foe(S,x,y);assert.strictEqual(L.validTarget(S,h,'shot',x,y),L.vis(S).has(I(x,y)));if(L.vis(S).has(I(x,y)))hit++;S.foes=[]}}assert(hit>5,'cells at range 7: '+hit)});

test('two clones that replay the same actions stay equal',()=>{let acts=0,eq=0,crit=0;for(let g=0;g<12;g++){const R=L.rng(g+50),S0=game(CLS.slice(0,2+g%5),900+g);S0.loot=[];const m=L.mapOf(S0);m.rooms.slice(1).forEach(r=>S0.loot.push({k:'chest',x:r.cells[0][0],y:r.cells[0][1]}));
    S0.heroes.forEach(h=>L.wear(h,'trinket',item('t'+h.id,'trinket',{crit:20,leech:10})));
    const A=plain(S0),B=plain(S0);for(let n=0;n<160;n++){const h=A.heroes[Math.floor(R()*A.heroes.length)],b=A.bag[Math.floor(R()*A.bag.length)],r=R();let a;
      if(n===60){const c=m.rooms[0].cells;[A,B].forEach(S=>{S.heroes.forEach((h,i)=>{h.x=c[i][0];h.y=c[i][1]});for(let i=0;i<4;i++)foe(S,c[8+i][0],c[8+i][1],{hp:12,id:'q'+i})})}
      if(A.mode==='combat'){const sk=L.CL[h.cls].sk[Math.floor(R()*3)],f=A.foes[0];a=r<.2?{t:'end'}:{t:'skill',h:h.id,s:sk,x:L.SK[sk].tg==='self'||!f?h.x:f.x,y:L.SK[sk].tg==='self'||!f?h.y:f.y}}
      else{const l=A.loot.find(l=>!l.used);a=r<.3&&l?{t:'move',h:h.id,x:l.x,y:l.y}:r<.7&&b?{t:'equip',h:h.id,id:b.id}:r<.85?{t:'unequip',h:h.id,slot:L.SLOTS[Math.floor(R()*3)]}:b?{t:'drop',id:b.id}:{t:'end'}}
      const x=L.apply(A,h.owner,a);assert.strictEqual(L.apply(B,h.owner,plain(a)),x);same(A,B);if(x){acts++;if(a.t==='equip')eq++;if(A.fx.some(f=>f.s==='crit'))crit++}}
    assert(JSON.stringify(A).length<60000)}console.log(`    ${acts} actions, ${eq} equips, ${crit} with crits`);assert(acts>400&&eq>20&&crit>5)});

const v1=()=>{const S=plain(game(['knight','mage'],77));S.v=1;S.heroes.forEach(h=>delete h.eq);delete S.bag;delete S.rc;delete S.found;delete S.lseed;S.heroes[0].items=['Whetstone'];S.heroes[0].pow+=1;S.floor=2;S.heroes[0].hp=17;return S};
test('migrate: a v1 run keeps its stats, is idempotent and plays on',()=>{const o=v1(),b=JSON.stringify(o),M=L.migrate(o);assert.strictEqual(JSON.stringify(o),b,'input changed');assert.strictEqual(M.v,L.newState().v);same(M.bag,[]);assert.strictEqual(M.rc,0);
  M.heroes.forEach((h,i)=>{same(stats(h),stats(o.heroes[i]));same(h.eq,{weapon:null,armor:null,trinket:null})});same(M.heroes[0].items,['Whetstone']);same(L.migrate(M),M);assert(L.okState(M));
  const c=L.mapOf(M).rooms[0].cells[6];M.loot=[{k:'chest',x:c[0],y:c[1]}];assert(L.apply(M,'p0',{t:'move',h:'h0',x:c[0],y:c[1]}));assert(M.found);same(L.migrate(M),M);
  const K=L.migrate(v1());foe(K,c[0],c[1]);K.foes[0].hp=5;[K.heroes[0].x,K.heroes[0].y]=L.cellsWithin(c[0],c[1],1).find(([x,y])=>L.mapOf(K).t[I(x,y)]&&L.canEnd(K,x,y,K.heroes[0]));assert(L.apply(K,'p0',{t:'skill',h:'h0',s:'strike',x:c[0],y:c[1]}));assert.strictEqual(K.mode,'explore');
  const l=L.newState('t','p0');L.apply(l,'p0',{t:'add',cls:'mage',name:'M'});const o1=plain(l);o1.v=1;delete o1.bag;delete o1.heroes[0].eq;const m1=L.loadState(o1);assert(m1&&L.apply(m1,'p0',{t:'start'}))});
test('a run started by a tab on the old page loses stale gear but keeps its stats',()=>{const S=L.newState('t','p0');for(const c of['knight','mage'])assert(L.apply(S,'p0',{t:'add',cls:c,name:c}));assert(L.apply(S,'p0',{t:'start'}));
  const it=L.genItem(L.rng(5),2,{slot:'weapon',cls:'knight',id:'i9'}),A=L.migrate(S);same(A,S);A.heroes[0].eq.weapon=it;A.bag=[it];A.seed=A.seed+1;// old code changes the seed only
  const b=stats(A.heroes[0]),M=L.migrate(A);same(stats(M.heroes[0]),b);same(M.heroes[0].eq,{weapon:null,armor:null,trinket:null});same(M.bag,[]);same(L.migrate(M),M)});
test('odd or newer states never crash the loader',()=>{for(const o of[null,undefined,7,'x',[],{},{v:1},{v:9,phase:'rift'},{...v1(),heroes:[null]},{...v1(),heroes:'no'},{...v1(),seen:''},{...v1(),floor:'2'},{...v1(),foes:[{kind:'__proto__'}]},{...v1(),heroes:[{cls:'constructor'}]}])assert.strictEqual(L.loadState(o),null);
  const n=L.loadState({...v1(),v:99,extra:{a:1}});assert(n&&n.v===99&&n.extra.a===1);const x=v1();x.bag=[null,{id:1},item('ok','armor',{arm:1})];x.heroes[0].eq={weapon:'sword'};const y=L.loadState(x);assert.strictEqual(y.bag.length,1);assert.strictEqual(y.heroes[0].eq.weapon,null)});

test('hostile actions are refused and change nothing',()=>{const S=game(['knight','rogue'],5);S.bag=[item('a','armor',{arm:1}),item('w','weapon',{pow:1},{w:'dagger'})];const bad=['__proto__','constructor','toString','',null,undefined,0,{},[],'nope'];
  for(const a of[null,undefined,5,'equip',{},{t:'__proto__'},{t:'equip'},{t:'unequip'},{t:'drop'}])refuse(S,'p0',a);
  for(const b of bad){refuse(S,'p0',{t:'equip',h:'h0',id:b});refuse(S,'p0',{t:'equip',h:b,id:'a'});refuse(S,'p0',{t:'unequip',h:'h0',slot:b});refuse(S,'p0',{t:'drop',id:b});refuse(S,'p0',{t:'move',h:'h0',x:b===0?.5:b,y:1});refuse(S,'p0',{t:'move',h:'h0',x:-1,y:3})}
  refuse(S,'p1',{t:'equip',h:'h0',id:'a'},'someone else’s hero');refuse(S,'p0',{t:'equip',h:'h0',id:'w'},'wrong class');refuse(S,'watcher',{t:'drop',id:'a'},'a watcher');refuse(S,'p0',{t:'unequip',h:'h0',slot:'armor'},'empty slot');
  assert(L.apply(S,'p0',{t:'equip',h:'h0',id:'a'}));refuse(S,'p1',{t:'unequip',h:'h0',slot:'armor'});
  const c=L.mapOf(S).rooms[0].cells[3];S.bag.push(item('b','armor',{arm:1}));foe(S,c[0],c[1]);refuse(S,'p0',{t:'equip',h:'h0',id:'b'},'equip in combat');refuse(S,'p0',{t:'unequip',h:'h0',slot:'armor'},'unequip in combat');refuse(S,'p0',{t:'drop',id:'b'},'drop in combat');
  for(const b of bad)refuse(S,'p0',{t:'skill',h:'h0',s:b,x:c[0],y:c[1]});for(const b of bad.slice(0,-1))refuse(S,'p0',{t:'skill',h:'h0',s:'strike',x:b===0?.5:b,y:c[1]});
  const l=L.newState('t','p0');for(const b of bad)refuse(l,'p0',{t:'add',cls:b,name:'x'});assert(L.apply(l,'p0',{t:'add',cls:'mage',name:{toString:1}}));assert.strictEqual(l.heroes[0].name,'Mage')});
test('a new run starts with empty slots and bag',()=>{const S=game(['knight']);S.bag=[item('a','armor',{arm:1,mhp:4})];L.apply(S,'p0',{t:'equip',h:'h0',id:'a'});S.phase='lost';assert(L.apply(S,'p0',{t:'lobby'}));assert(L.apply(S,'p0',{t:'start'}));same(S.bag,[]);const h=S.heroes[0];same(h.eq,{weapon:null,armor:null,trinket:null});assert.strictEqual(h.arm,L.CL.knight.arm);assert.strictEqual(h.mhp,L.CL.knight.hp)});
test('loot is made for the higher of the floor and the best hero’s level',()=>{const S=game(['knight','mage']);for(const [f,a,b] of[[1,5,2],[4,1,2],[3,3,1]]){S.floor=f;S.heroes[0].lvl=a;S.heroes[1].lvl=b;const it=L.dropLoot(S,0,0);assert.strictEqual(it.ilvl,Math.max(f,a,b),[f,a,b]+'')}});
test('a chest record that lacks its worn or left-behind list is dropped on load',()=>{const S=game(['knight']),c=L.mapOf(S).rooms[0].cells[6];S.loot=[{k:'chest',x:c[0],y:c[1]}];assert(L.apply(S,'p0',{t:'move',h:'h0',x:c[0],y:c[1]}));same(L.migrate(plain(S)).found,S.found);
  for(const k of['eq','lost'])for(const bad of[undefined,null,'x',{}]){const o=plain(S);bad===undefined?delete o.found[k]:o.found[k]=bad;assert.strictEqual(L.migrate(o).found,null,k+' '+bad)}});
test('a chest record whose list of found things is missing or holds a broken one is dropped on load',()=>{const S=game(['knight']),c=L.mapOf(S).rooms[0].cells[6];S.loot=[{k:'chest',x:c[0],y:c[1]}];assert(L.apply(S,'p0',{t:'move',h:'h0',x:c[0],y:c[1]}));same(L.migrate(plain(S)).found,S.found);
  for(const bad of[undefined,null,'x',{},[null],[{}],[{...S.found.items[0],slot:'hat'}],[S.found.items[0],{...S.found.items[0],rar:9}]]){const o=plain(S);bad===undefined?delete o.found.items:o.found.items=bad;assert.strictEqual(L.migrate(o).found,null,JSON.stringify(bad))}});
test('items found by chance come in every rarity, legendary included',()=>{const n=[0,0,0,0];for(let s=0;s<4000;s++)n[L.genItem(L.rng(s*7+1),1+s%10).rar]++;assert(n.every(x=>x>0),n+'')});
test('a legendary item has a name of its own, a rare one does not',()=>{for(let s=0;s<600;s++){const it=L.genItem(L.rng(s),1+s%10,{min:2+s%2});assert.strictEqual(it.n.includes(', '+it.base+' of '),it.rar===3,it.rar+' '+it.n)}});
test('a full bag with a tie for least value leaves the oldest of them behind and keeps the new find',()=>{const S=game(['knight']);for(let i=0;i<L.BAG;i++)S.bag.push(item('b'+i,'armor',{arm:2}));assert.strictEqual(L.stow(S,item('n','armor',{arm:2})).id,'b0');assert(S.bag.some(b=>b.id==='n'))});
test('the bag keeps every find until it holds BAG of them, and only a find past that leaves something behind',()=>{const S=game(['knight']);for(let i=1;i<L.BAG;i++)S.bag.push(item('b'+i,'armor',{arm:2}));assert.strictEqual(L.stow(S,item('n','armor',{arm:1})),null);assert.strictEqual(S.bag.length,L.BAG);assert(S.bag.some(b=>b.id==='n')&&!S.log.some(l=>/bag is full/.test(l.t)))});
test('an item with a stat below zero, a fraction or a text is dropped on load, one with a whole number stays',()=>{const x=v1(),ok=item('ok','armor',{arm:1});x.bag=[item('n','armor',{arm:-3}),item('f','armor',{arm:1.5}),item('s','armor',{arm:'2'}),ok];same(L.loadState(x).bag,[ok])});
test('a full bag counts only the stats an item has: a find with one of the stats every item in it has is the one left behind',()=>{const S=game(['knight']);for(let i=0;i<L.BAG;i++)S.bag.push(item('b'+i,'trinket',{crit:1,pow:1,arm:1}));
  assert.strictEqual(L.stow(S,item('n','trinket',{crit:1})).id,'n');assert.strictEqual(S.bag.length,L.BAG);assert(!S.bag.some(b=>b.id==='n'))});
test('a stat of exactly zero is a whole number too: the item stays on load',()=>{const x=v1(),it=item('z','armor',{arm:0,mhp:3});x.bag=[it];same(L.loadState(x).bag,[it])});
console.log('PASS: loot rules');

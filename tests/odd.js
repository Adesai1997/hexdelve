// Odd data from other members, and texts against rules. Usage: node tests/odd.js   (exits non-zero on the first failure)
const assert=require('assert'),fs=require('fs'),path=require('path');const L=require('./logic.js');const {W,H,I}=L;
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)},DIR=path.join(__dirname,'saves');
const SAVES=fs.readdirSync(DIR).filter(f=>f.endsWith('.json')).sort().flatMap(f=>Object.values(JSON.parse(fs.readFileSync(path.join(DIR,f),'utf8')).states));
const play=SAVES.filter(S=>S.phase==='play'),lobby=SAVES.find(S=>S.phase==='lobby');
const named=n=>{const S=L.newState('t','a');assert(L.apply(S,'a',{t:'add',cls:'mage',name:n}));return S.heroes[0].name},loaded=n=>{const S=plain(lobby);S.heroes[0].name=n;return L.loadState(S).heroes[0].name};
const both=(n,want)=>{assert.strictEqual(named(n),want,'added');assert.strictEqual(loaded(n),want==='Mage'?L.CL[lobby.heroes[0].cls].n:want,'loaded')};

test('a party can’t pass for a solo game, and a solo save still loads',()=>{for(const S of SAVES){const x=plain(S);x.solo=true;const T=L.loadState(x);assert(T&&!('solo' in T));same(T,L.loadState(plain(S)))}
  // The page: whatever loads a state either leaves solo off or is startSolo or behind, which put it back on. The open-party list loads party rows only to check them, without solo
  const src=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8').split('// ===== app state')[1];assert.strictEqual(src.split('loadState(').length-1,5,'a new caller of loadState: does it need solo?');assert(/function startSolo[\s\S]{0,300}loadState\([\s\S]{0,250}T\.solo=true/.test(src));assert(/function behind[\s\S]{0,400}loadState\([\s\S]{0,300}T\.solo=true;setState/.test(src))});
test('seeds without a map are refused, those a run can have never are',()=>{for(const s of[1e300,-1e300,2**60,.5,1e9+.5,null,'5',{},[]]){const x=plain(play[0]);x.seed=x.lseed=x.useed=s;assert.strictEqual(L.loadState(x),null,String(s));const y=plain(lobby);y.seed=s;const T=L.loadState(y);assert(T&&L.apply(T,T.heroes[0].owner,{t:'start'}),'a party room has no use for the old seed')}
  const R=L.rng(4);for(let i=0;i<600;i++){const s=i<3?[0,1,999999999][i]:(R()*1e9)|0,x=plain(play[i%play.length]);x.seed=x.lseed=x.useed=s;assert(L.loadState(x),s);if(i<60)assert(L.mapOf(x),s)}});
test('floors and levels a run can’t reach are refused',()=>{const load=(f,l)=>{const x=plain(play[0]);x.floor=f;x.heroes[0].lvl=l;return!!L.loadState(x)};assert(load(1,1)&&load(L.FLOORS,99));for(const[f,l]of[[L.FLOORS+1,1],[0,1],[1,100],[1,0]])assert(!load(f,l),`floor ${f}, level ${l}`)});
test('names: at most 16 letters, never half an emoji, and no character that turns the text around it',()=>{
  both('x'.repeat(5000),'x'.repeat(16));both('W'.repeat(16),'W'.repeat(16));both('  Ana  ','Ana');for(const n of['',' ','‮','⁦ ⁩',null,7,{},['a']])both(n,'Mage');
  both('‮evil','evil');both('a‪b‫c‬d‭e⁦f⁧g⁨h⁩i‎j‏k','abcdefghijk');both('‮'.repeat(20)+'Ana','Ana');
  // Hebrew, Arabic, Persian with its joiner, accents, emoji made of several
  for(const n of['דוד המלך','יְרוּשָׁלַיִם','محمد علي','می‌خواهم','Zoë','é','👩‍🚀 Ada','👨‍👩‍👧‍👦','❤️‍🔥','👍🏽','🇳🇱','李小龍','x'.repeat(15)+'é'])both(n,n);
  // The cut falls inside an emoji, or between one and its joiner
  both('x'.repeat(15)+'😀','x'.repeat(15));both('x'.repeat(14)+'😀y','x'.repeat(14)+'😀');both('x'.repeat(13)+'👩‍🚀',('x'.repeat(13)+'👩'));both('x'.repeat(12)+'👩‍🚀','x'.repeat(12)+'👩');both('x'.repeat(15)+' yz','x'.repeat(15));
  const whole=s=>!/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/.test(s);for(let k=0;k<17;k++)assert(whole(named('x'.repeat(k)+'👩‍🚀👨‍👩‍👧‍👦😀'.repeat(3))));
  // Once loaded it stays as it is, and names that were there before are left alone
  for(const n of['x'.repeat(15)+' yz','a‮','x'.repeat(15)+'\ud83d'])assert.strictEqual(loaded(loaded(n)),loaded(n));assert.strictEqual(loaded('x'.repeat(15)+'\ud83d'),'x'.repeat(15)+'\ud83d')});
test('other texts in a state are cut and cleaned the same way',()=>{const S=plain(play.find(S=>S.bag&&S.bag.length)),it=S.bag[0],long='‮'+'y'.repeat(5000);it.n=it.base=long;it.w=it.w&&long;S.heroes[0].eq.trinket={...it,slot:'trinket'};S.log.push({t:long,k:''});S.code=long;S.heroes[0].items=[long,7,null];const T=L.loadState(S);
  for(const t of[T.bag[0].n,T.bag[0].base,T.heroes[0].eq.trinket.n,T.log[T.log.length-1].t,T.code,...T.heroes[0].items])assert(/^y+$/.test(t)&&t.length<=500,t.length);
  // Names of real items are never cut
  let most=0;for(let s=1;s<20000;s++){const n=L.genItem(L.rng(s*7717),1+s%10,{min:s%4}).n;most=Math.max(most,n.length)}assert(most<80,most)});
test('the kind of a log line from a party is cut short as well, and a hero’s id there stays whole',()=>{const S=plain(play[0]),id=S.heroes[0].id;S.log.push({t:'a',k:'k'.repeat(50)},{t:'b',k:id});const [a,b]=L.loadState(S).log.slice(-2);assert.strictEqual(a.k,'k'.repeat(9));assert.strictEqual(b.k,id)});

// Everything the page works out from a state without changing it. Returns the texts
function look(S){const t=[],say=x=>{assert.strictEqual(typeof x,'string');t.push(x)},num=(...a)=>a.forEach(x=>assert(Number.isFinite(x),'shown as a number: '+x));say(S.code);S.log.forEach(l=>say(l.t));
  const gearTxt=it=>{if(!it)return;say(it.n);say(L.itemTxt(it));say(L.itemKind(it));num(it.ilvl,L.worth(it))};
  for(const h of S.heroes){say(h.name);h.items.forEach(say);num(h.hp,h.mhp,h.lvl,h.ap,h.mp,h.mv,h.pow,h.arm,h.due,...Object.values(h.cd),L.gear(h,'crit'),L.gear(h,'leech'));L.SLOTS.forEach(s=>gearTxt(h.eq[s]));L.effects(h).forEach(say);h.up.forEach(u=>say(L.upGain(u)));h.pick.forEach(u=>say(L.upTxt(h,u)));assert('p'+h.id+h.owner)}
  S.bag.forEach(it=>{gearTxt(it);S.heroes.forEach(h=>L.canUse(h,it))});if(S.found){say(S.seed+':'+S.found.n);S.found.items.forEach(gearTxt)}L.owners(S);S.fx.forEach(f=>{say(f.s)});if(S.phase==='lobby')return t;
  num(S.floor,S.round,L.runeDmg(S),L.scale(S.heroes.length).hp);say(L.THEME[L.themeOf(S.floor)]);assert(L.mapOf(S),'a map');const V=L.vis(S);assert(V.size||!L.live(S).length);
  for(const h of S.heroes){const P=L.paths(S,h);for(let i=0;i<W*H;i++)if(P.d[i]>0)L.canEnd(S,i%W,(i/W)|0,h);L.canStill(S,h);num(L.heroTakes(h,L.runeDmg(S)));
    for(const id of[...L.CL[h.cls].sk,'revive']){const sk=L.skOf(h,id);say(L.skTxt(h,id));L.skillOk(S,h,id);L.useful(S,h,id);for(const [x,y] of L.cellsWithin(h.x,h.y,L.skRange(h,sk)))if(L.validTarget(S,h,id,x,y)&&sk.aoe)L.cellsWithin(x,y,sk.aoe)}}
  for(const f of S.foes){say(L.foeName(f));num(f.hp,f.mhp,f.dmg,f.arm,L.foeMv(f));L.effects(f).forEach(say);say(L.intentTxt(S,f));L.threat(S,f);for(const h of S.heroes)for(const id of L.CL[h.cls].sk)say(L.previewTxt(S,h,id,f))}
  return t}
const fine=t=>t.forEach(x=>assert(!/undefined|NaN|\[object|Infinity/.test(x)&&x.length<1200,x.slice(0,120)));
test('real saves show no odd text',()=>SAVES.forEach(S=>fine(look(L.loadState(S)))));
// One or two values anywhere in a real save are swapped for something else, dropped, or repeated a few thousand times. Then the save is refused, or the page can work with it
const LONG='W'.repeat(5000),BAD=()=>[null,true,false,0,-1,.5,1e300,-1e300,2**40,99,1e5,'',LONG,'5','knight','__proto__','toString',[],{},{toString:1},{length:1e9},[null],['knight'],[[]],{a:{toString:1}}];
function nodes(o,at=[],out=[]){if(o&&typeof o==='object')for(const k of Object.keys(o)){out.push([o,k,at.concat(k).join('.')]);nodes(o[k],at.concat(k),out)}return out}
test('a save changed at random is refused, or everything can still be shown',()=>{const N=+process.env.ODD||6000,R=L.rng(+process.env.SEED||11),pk=a=>a[Math.floor(R()*a.length)];let ok=0,slow=0,worst='';
  for(let n=0;n<N;n++){const S=plain(pk(SAVES)),did=[];L.migrate(S);const x=R()<.5?L.migrate(S):S;
    for(let k=0;k<1+(R()<.3);k++){const all=nodes(x),kinds=[...new Set(all.map(a=>a[2].replace(/\.\d+/g,'.#')))],kind=pk(kinds),[o,key,at]=pk(all.filter(a=>a[2].replace(/\.\d+/g,'.#')===kind)),v=o[key];
      if(R()<.12){delete o[key];did.push('no '+at)}else if(Array.isArray(v)&&v.length&&R()<.5){const c=R()<.5?3000:7;o[key]=Array.from({length:c},(_,i)=>plain(v[i%v.length]??null));did.push(`${at} x${c}`)}else{const b=pk(BAD());o[key]=b;did.push(`${at} = ${JSON.stringify(b).slice(0,40)}`)}}
    const t=performance.now();try{const T=L.loadState(x);if(T){ok++;same(L.migrate(T),T,'loading twice');fine(look(T))}}catch(e){throw new Error(did.join(', ')+': '+e.stack)}
    const ms=performance.now()-t;if(ms>slow){slow=ms;worst=did.join(', ')}}
  console.log(`    ${N} odd saves, ${ok} of them shown, the slowest in ${Math.round(slow)} ms (${worst})`);assert(ok>N*.3&&slow<4000,worst)});

// Texts against rules: every skill is used as it is and with each upgrade, and what happens is compared with its words
// The first hero stands in the middle of a room, hurt, with a fallen one and two foes nearby
function room(cls,up){const S=L.newState('t','a');for(const c of[cls,'knight'])L.apply(S,'a',{t:'add',cls:c});L.apply(S,'a',{t:'start'});S.seed=S.lseed=S.useed=9;L.populate(S);const m=L.mapOf(S),c=m.rooms.find(r=>r.r===3&&r.cells.length>30).cells;S.loot=[];S.traps=[];S.mode='combat';S.round=1;S.seen='1'.repeat(W*H);
  S.heroes.forEach((h,i)=>{[h.x,h.y]=c[i];h.mhp=999;h.hp=500;h.ap=3;h.mp=0});const h=S.heroes[0],k=S.heroes[1];if(up){h.lvl=2;h.up=[up];for(const x of L.FLAT)h[x]+=(L.UP[up].st||{})[x]||0}k.down=true;k.hp=0;h.st={poison:9,pd:0,burn:9,bd:0};
  S.foes=[2,9].map((i,n)=>({id:'f'+n,kind:'goblin',x:c[i][0],y:c[i][1],hp:900,mhp:900,dmg:3,arm:0,awake:true,g:1,st:{}}));return S}
test('skill texts say what the skills do, with every upgrade',()=>{let n=0;for(const cls in L.CL)for(const up of['',...Object.keys(L.UP).filter(u=>!L.UP[u].cls||L.UP[u].cls===cls)])for(const id of[...L.CL[cls].sk,'revive']){
  const S=room(cls,up),[h,k]=S.heroes,[f]=S.foes,sk=L.skOf(h,id),txt=L.skTxt(h,id),at=`${id}${up&&' with '+up}: ${txt}`,num=re=>{const m=txt.match(re);return m?+m[1]:0},says=(re,is)=>assert.strictEqual(re.test(txt),!!is,at+' '+re);n++;
  const on=sk.tg==='self'||id==='mend'?h:sk.tg==='down'?k:f,free=L.cellsWithin(h.x,h.y,9).filter(([x,y])=>L.validTarget(S,h,id,x,y)),go=(S,o)=>L.apply(S,'a',{t:'skill',h:S.heroes[0].id,s:id,x:o.x,y:o.y});
  if(sk.tp){const far=Math.max(...free.map(([x,y])=>L.hd(x,y,h.x,h.y)));assert(far<=num(/up to (\d+)/)&&free.every(([x,y])=>!L.occupied(S,x,y)),at);continue}
  // What it does to heroes
  const A=plain(S);assert(go(A,on),at);const[a,b]=A.heroes;if(up!=='leech')says(/heals you/i,a.hp>500);if(sk.heal)assert.strictEqual(a.hp-500,num(/for (\d+)/),at);
  const B=plain(S);if(id==='mend')assert(go(B,k),at);const up2=(id==='mend'?B:A).heroes[1];says(/fallen/,!up2.down);if(id==='revive')assert.strictEqual(up2.hp,Math.ceil(up2.mhp*num(/(\d+)% health/)/100),at);else if(sk.heal)assert.strictEqual(up2.hp,num(/for (\d+)/),at);
  says(/cures poison and fire/,!a.st.poison&&!a.st.burn);says(/armor/,sk.guard);if(sk.guard)assert.strictEqual(L.heroTakes(h,50)-L.heroTakes(a,50),num(/\+(\d+) armor/),at);
  // What it does to a foe, and for how long
  const g=A.foes[0],crit=A.fx.some(x=>x.s==='crit'&&x.x===f.x&&x.y===f.y),hit=(f.hp-g.hp)/(crit?2:1);assert.strictEqual(hit,sk.dmg?num(/for (\d+)/):0,at);says(/half the damage/,sk.leech);if(sk.aoe&&sk.tg==='hex'){const m=num(/on (\d+) hexes/);assert.strictEqual(L.cellsWithin(13,9,sk.aoe).length,m,at)}
  const reach=Math.max(...L.cellsWithin(13,9,12).filter(([x,y])=>L.hd(13,9,x,y)<=(sk.ally||sk.tg==='self'&&sk.aoe?sk.aoe:L.skRange(h,sk))).map(([x,y])=>L.hd(13,9,x,y)));if(sk.tg!=='self'||sk.aoe)assert(/adjacent/.test(txt)?reach===1:new RegExp(`(within|at range) ${reach}\\b`).test(txt),at);
  const T=plain(A),last={stun:0,root:0,vuln:0,poison:0};T.heroes.forEach(x=>{x.down=false;x.hp=x.mhp=1e6;x.st={}});if(T.foes[0].st)for(let r=0;r<7;r++){const q=T.foes[0],s=plain(q.st),was=q.hp;for(const x in last)if(s[x])last[x]++;if(s.vuln)assert.strictEqual(L.foeTakes(q,10),15);
    assert(L.apply(T,'a',{t:'end'}),at);if(was-T.foes[0].hp)assert.strictEqual(was-T.foes[0].hp,num(/: (\d+) damage a turn/),at)}
  for(const[x,re]of[['stun',/stuns it for (\d+) turn/],['root',/roots [\w ]+ for (\d+) turn/],['vuln',/50% more damage.* for (\d+) turn/],['poison',/damage a turn for (\d+) turn/]])assert.strictEqual(num(re),last[x],`${at} ${x}`)
  // Cooldown: the rounds until it can be used again
  const C=plain(A);let w=0;C.heroes.forEach(x=>{x.down=false;x.hp=x.mhp=1e6;x.st={}});while(C.heroes[0].cd[id]&&w<9){assert(L.apply(C,'a',{t:'end'}));w++}assert.strictEqual(w,/Once a round/.test(txt)?1:num(/Cooldown (\d+) rounds/),at)}
  assert(n>150,n)});
test('doom raises hits, not poison, and says so',()=>{const S=room('warlock'),f=S.foes[0];f.st={vuln:2,poison:2,pd:4};const hp=f.hp;L.apply(S,'a',{t:'end'});assert.strictEqual(hp-S.foes[0].hp,4);assert.strictEqual(L.foeTakes(S.foes[0],10),15);assert(/from hits, but not from poison/.test(L.skTxt(S.heroes[0],'doom'))&&/from hits/.test(L.effects(S.foes[0]).join()))});
// Online every action is load, apply and write. A list where names belong would take them and lose them on the write: a round that never ends, a cooldown that never starts
test('lists in place of ready, cooldowns and effects are put right, not refused',()=>{for(const S0 of play){const x=plain(S0);x.ready=[];x.heroes.forEach(h=>{h.cd=[];h.st=[5]});x.foes.forEach(f=>f.st=[]);const T=L.loadState(x);assert(T);same([T.ready,...T.heroes.flatMap(h=>[h.cd,h.st]),...T.foes.map(f=>f.st)],Array(1+2*T.heroes.length+T.foes.length).fill({}));same(L.migrate(T),T)}
  const S=room('knight'),[h,k]=S.heroes,f=S.foes[0];Object.assign(k,{down:false,hp:30,owner:'b'});S.ready=[];h.cd=[];let store=JSON.stringify(S);const go=(u,a)=>{const T=L.loadState(JSON.parse(store)),ok=!!T&&L.apply(T,u,a);if(ok)store=JSON.stringify(T);return ok},now=()=>JSON.parse(store);
  assert(go('a',{t:'skill',h:h.id,s:'bash',x:f.x,y:f.y}));assert(now().heroes[0].cd.bash>0);assert(!go('a',{t:'skill',h:h.id,s:'bash',x:f.x,y:f.y}),'the cooldown holds');
  assert(go('a',{t:'end'})&&go('b',{t:'end'}));assert.strictEqual(now().round,2,'the round ends')});
// did: the page keeps the ids of its last few actions when it writes, and the lost-move check counts on no list being longer
test('a list of action ids longer than the page keeps loads as its newest ones, as many as the page keeps',()=>{const m=/N\.did=\[\.\.\.N\.did,id\]\.slice\(-(\d+)\)/.exec(fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8'));assert(m,'the page’s own write of did');const keep=+m[1];
  for(const n of[keep-1,keep,keep+1,keep+9]){const x=plain(play[0]);x.did=Array.from({length:n},(_,i)=>'a'+i);const T=L.loadState(x);same(T.did,x.did.slice(-keep),String(n));same(L.migrate(T),T)}});
// A page that is behind sends its action with k, the run and floor it was made on. Online that action is applied to whatever the party holds when it lands
test('an action made on another floor or in another run is refused, without k or with the right one it counts',()=>{
  const where=S=>S.seed+':'+S.floor,step1=(S,h)=>{const P=L.paths(S,h),k=P.d.findIndex((d,i)=>d===1&&L.canEnd(S,i%W,i/W|0,h));assert(k>=0);return{x:k%W,y:k/W|0}};
  const calm=()=>{const S=room('knight');S.mode='explore';S.foes=[];S.heroes[1].down=false;S.heroes[1].hp=30;return S};
  const ways={
    move:[calm,S=>({t:'move',h:S.heroes[0].id,...step1(S,S.heroes[0])})],
    skill:[()=>room('knight'),S=>{const h=S.heroes[0];for(const s of L.CL[h.cls].sk)for(const[x,y]of L.cellsWithin(h.x,h.y,9))if(L.skillOk(S,h,s)&&L.validTarget(S,h,s,x,y))return{t:'skill',h:h.id,s,x,y};assert.fail('no skill to use')}],
    end:[()=>room('knight'),S=>({t:'end',r:S.round})],
    force:[()=>{const S=room('knight'),k=S.heroes[1];Object.assign(k,{down:false,hp:30,owner:'b'});S.ready={a:true};S.at=1e12;return S},S=>({t:'force',now:S.at+120000,r:S.round,rev:S.rev})],
    pick:[()=>{const S=calm(),h=S.heroes[0];h.pick=L.rollUps(L.rng(5),h);return S},S=>({t:'pick',h:S.heroes[0].id,id:S.heroes[0].pick[1],of:S.heroes[0].pick.join()})],
    'give up alone':[()=>{const S=room('knight');S.solo=true;return S},()=>({t:'lobby'})],
    'back from a win':[()=>{const S=room('knight');S.phase='won';return S},()=>({t:'lobby'})],
    'back from a loss':[()=>{const S=room('knight');S.phase='lost';return S},()=>({t:'lobby'})]};
  for(const n in ways){const[mk,act]=ways[n],S0=mk(),a=act(S0),here=where(S0);
    for(const k of[S0.seed+':'+(S0.floor+1),S0.seed+':'+(S0.floor-1),(S0.seed+1)+':'+S0.floor,'',0,'x'])
      {const S=plain(S0);if(S0.solo)S.solo=true;assert(!L.apply(S,'a',{...a,k}),`${n} with k ${k}`);same(S,S0,`${n}: nothing changes`)}
    for(const k of[undefined,null,here]){const S=plain(S0);if(S0.solo)S.solo=true;assert(L.apply(S,'a',k===undefined?a:{...a,k}),`${n} with k ${k}`)}}
  // Two tabs show the same choice. The first takes it and the next level’s choices come up; the press in the second tab must not take one of those
  // The choice is a general one, as those may be taken again: one for the class never is
  const S=ways.pick[0](),h=S.heroes[0];h.due=1;const first=h.pick.join(),u=h.pick.find(x=>!L.UP[x].cls);assert(L.apply(S,'a',{t:'pick',h:h.id,id:u,of:first}));assert.strictEqual(S.heroes[0].due,0);S.heroes[0].pick=[u,...S.heroes[0].pick.filter(x=>x!==u)].slice(0,3);
  const b=plain(S);assert(!L.apply(S,'a',{t:'pick',h:h.id,id:u,of:first}),'the same press from the other tab');same(S,b);for(const of of['',u,7])assert(!L.apply(S,'a',{t:'pick',h:h.id,id:u,of}));assert(L.apply(plain(S),'a',{t:'pick',h:h.id,id:u}),'an older page sends no of');assert(L.apply(S,'a',{t:'pick',h:h.id,id:u,of:S.heroes[0].pick.join()}))});
test('effects without a place on the map, a text or a colour are dropped on load, good ones stay',()=>{const S=plain(play[0]),ok={x:3,y:4,s:'-2',c:'#fff'};S.fx=[ok,{...ok,x:'3'},{...ok,y:4.5},{...ok,s:7},{...ok,c:7},{x:3,y:4,s:'d'},{}];same(L.loadState(S).fx,[ok])});
test('loot of a kind the game does not know, or off the map, is refused; good loot loads',()=>{const S=plain(play[0]);S.loot.push({k:'chest',x:3,y:4});assert(L.loadState(S));for(const l of[{k:'gold',x:3,y:4},{k:'chest',x:-1,y:4},{k:'chest',x:W,y:4},{k:'shrine',x:3,y:H},{k:'stairs',x:1.5,y:4},{k:'chest'}]){const x=plain(play[0]);x.loot.push(l);assert.strictEqual(L.loadState(x),null,JSON.stringify(l))}});
test('runes off the map, or not on a whole hex, are dropped on load; good ones stay, each once',()=>{const S=plain(play[0]),k=I(3,4);S.tf=S.seed+':'+S.floor;S.traps=[k,W*H,-1,1.5,'7',null,k,W*H-1];same(L.loadState(S).traps,[k,W*H-1])});
test('party data with as many foes as the map has hexes still loads, one more is refused',()=>{const f=play.find(S=>S.foes.length).foes[0];for(const n of[W*H,W*H+1]){const x=plain(play[0]);x.foes=Array.from({length:n},(_,i)=>({...plain(f),id:'f'+i}));assert.strictEqual(!!L.loadState(x),n===W*H,String(n))}});
test('a party code is kept whole up to the loader’s nine letters, and cut there past it',()=>{for(const [n,want] of[[5,5],[9,9],[12,9]]){const x=plain(play[0]);x.code='c'.repeat(n);assert.strictEqual(L.loadState(x).code,'c'.repeat(want),String(n))}});
test('a party document that is no object at all loads as nothing, and migrate says so without a throw',()=>{for(const o of[7,.5,0,'g/ABCDE','',true,false,null,undefined,[],[{}]]){assert.strictEqual(L.loadState(o),null,String(o));assert.strictEqual(L.migrate(o),null,String(o))}});
test('party data of an older run with a hole in its hero list: migrate goes on without a throw, and the page refuses it',()=>{const S=plain(play[0]);S.useed=S.seed+1;S.heroes.push(null);const M=L.migrate(S);assert(M&&M.useed===S.seed);assert.strictEqual(L.loadState(S),null)});
test('party data of a run an older tab began, with a hole in its hero list: migrate drops the gear of the others without a throw, and the page refuses it',()=>{const S=plain(play.find(x=>x.phase==='play'));S.lseed=S.seed+1;S.heroes.push(null);const M=L.migrate(S);assert(M&&M.lseed===S.seed);assert(M.heroes.filter(h=>h).every(h=>L.SLOTS.every(k=>!h.eq||h.eq[k]==null)));assert.strictEqual(L.loadState(S),null)});
test('party data with a body between fights: it can neither take gear off nor put it on, and stays a body on 0 HP',()=>{const S=room('mage'),k=S.heroes[1],gem={id:'g1',slot:'armor',base:'Quilted Robe',rar:0,ilvl:1,n:'Quilted Robe',af:[],st:{mhp:4}};
  S.mode='explore';S.foes=[];k.eq.armor=gem;k.mhp+=4;S.bag=[{...gem,id:'g2',slot:'trinket',base:'Copper Ring',n:'Copper Ring'}];const T=L.loadState(plain(S));assert(T&&T.heroes[1].down);const b=plain(T);
  assert(!L.apply(T,'a',{t:'unequip',h:k.id,slot:'armor'}),'take off');assert(!L.apply(T,'a',{t:'equip',h:k.id,id:'g2'}),'put on');same(T,b);assert(T.heroes[1].hp===0&&T.heroes[1].down)});
test('party data with a resting Bone Warden that poison fells: the run is won there, and no foe acts after it',()=>{const S=room('mage'),h=S.heroes[0],[a,b]=S.foes;S.foes=[{...b,id:'w',kind:'warden',hp:3,mhp:70,awake:false,g:2,st:{poison:2,pd:5}},{...a,dmg:9}];
  const T=L.loadState(plain(S));assert(T);assert(L.apply(T,'a',{t:'end'}));assert.strictEqual(T.phase,'won');assert.strictEqual(T.heroes[0].hp,h.hp,'nobody is hit after the win');assert.strictEqual(T.log[T.log.length-1].t,'The Bone Warden crumbles. The Depths are yours.')});
test('party data with a count of level-ups owed that is negative, fractional or no number at all: it loads as none owed',()=>{const S=play.find(S=>S.heroes.some(h=>h.lvl>1)),i=S.heroes.findIndex(h=>h.lvl>1);
  for(const d of[-2,-1,.5,1.5,'1',true,[1],{}]){const x=plain(S);x.heroes[i].due=d;const T=L.loadState(x);assert(T,JSON.stringify(d));assert.strictEqual(T.heroes[i].due,0,JSON.stringify(d))}});
test('party data with another class’s upgrade, or one the game does not know, among those a hero took or is offered: it loads as if they were not there',()=>{let n=0;
  for(const S of play)S.heroes.forEach((h,i)=>{if(!Array.isArray(h.up)||!Array.isArray(h.pick)||!h.up.length&&!h.pick.length)return;const want=L.loadState(plain(S)),other=Object.keys(L.UP).find(u=>L.UP[u].cls&&L.UP[u].cls!==h.cls);assert(want);
    for(const k of['up','pick'])for(const u of[other,'nope']){const x=plain(S);x.heroes[i][k]=[u,...x.heroes[i][k]];const T=L.loadState(x);assert(T,`${k} ${u}`);same(T,want,`${k} ${u}`);n++}});
  assert(n>=20,'cases: '+n)});
test('party data with a foe armored past any blow: a hit still takes at least 1 HP, as the card says',()=>{const S=room('mage');S.foes[0].arm=99;const T=L.loadState(plain(S)),h=T.heroes[0],f=T.foes[0],was=f.hp;
  for(const st of[{},{vuln:2}]){f.st=st;const p=L.preview(T,h,'bolt',f);assert(p.d>=1,JSON.stringify(st));assert(L.previewTxt(T,h,'bolt',f).includes(`${p.d} damage`))}
  const p=L.preview(T,h,'bolt',f);assert(L.apply(T,'a',{t:'skill',h:h.id,s:'bolt',x:f.x,y:f.y}));assert.strictEqual(was-f.hp,p.d);assert(was-f.hp>=1)});
test('party data with more heroes than a party room takes is refused, in the room and in a run',()=>{const S=L.newState('t','a');let n=0;while(n<50&&L.apply(S,'a',{t:'add',cls:Object.keys(L.CL)[n%Object.keys(L.CL).length],name:'x'+n}))n++;assert(n>1&&n<50,'the room stops at '+n);
  const more=X=>{const x=plain(X);x.heroes.push({...x.heroes[0],id:'more'});return x};assert(L.loadState(plain(S)),'a full room loads');assert.strictEqual(L.loadState(more(S)),null,'one more in the room');
  assert(L.apply(S,'a',{t:'start'}));assert(L.loadState(plain(S)),'a full party’s run loads');assert.strictEqual(L.loadState(more(S)),null,'one more in the run')});
test('a stun of more than one turn says how many it takes',()=>{for(const n of[2,3])assert.strictEqual(L.effects({st:{stun:n}})[0],`Stunned: loses its next ${n} turns.`)});
test('a hero whose gear is null in party data loads with empty slots',()=>{for(const X of[lobby,play[0]]){const S=plain(X);S.heroes[0].eq=null;const T=L.loadState(S);assert(T,'loads');same(T.heroes[0].eq,Object.fromEntries(L.SLOTS.map(s=>[s,null])))}});
console.log('PASS: odd data and texts');

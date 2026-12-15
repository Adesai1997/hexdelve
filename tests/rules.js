// Rules test for fallen heroes, resting foes, small parties and the End turn question. Usage: node tests/rules.js   (exits non-zero on the first failure)
const assert=require('assert');const L=require('./logic.js');const {W,H,I}=L;
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)};
let seed=5000;
// A fight on a hand-made map: floor is a list of hexes, heroes are [class,x,y] owned by p0, foes are [kind,x,y,more]
function fight(floor,heroes,foes){const S=L.newState('t','p0');heroes.forEach(([c],i)=>L.apply(S,'p0',{t:'add',cls:c,name:'H'+i}));assert(L.apply(S,'p0',{t:'start'}));
  S.seed=S.lseed=++seed;S.loot=[];const m=L.mapOf(S);delete m.lc;delete m.vc;m.t.fill(0);floor.forEach(([x,y])=>m.t[I(x,y)]=1);S.seen='1'.repeat(W*H);
  S.heroes.forEach((h,i)=>Object.assign(h,{id:'h'+i,x:heroes[i][1],y:heroes[i][2],ap:2,mp:h.mv,cd:{},st:{}}));
  S.foes=(foes||[]).map(([kind,x,y,o],i)=>({id:'f'+i,kind,x,y,hp:60,mhp:60,dmg:1,arm:0,awake:true,g:1,st:{},...o}));S.mode='combat';S.round=1;S.ready={};return S}
const fall=h=>Object.assign(h,{down:true,hp:0,ap:0,mp:0}),at=h=>[h.x,h.y];
const row=(y,a,b)=>Array.from({length:b-a+1},(_,i)=>[a+i,y]),hall=row(8,2,12),yard=[4,5,6,7,8,9].flatMap(y=>row(y,4,12));
const act=(S,a)=>L.apply(S,'p0',a),skill=(S,h,s,x,y)=>act(S,{t:'skill',h,s,x,y});
const apart=S=>{const k=[...S.heroes.filter(h=>!h.down),...S.foes].map(u=>I(u.x,u.y));assert.strictEqual(new Set(k).size,k.length,'two living units share a hex')};

test('a living hero may stop on a body, and is the one found there',()=>{const S=fight(hall,[['knight',4,8],['rogue',6,8],['mage',5,8]],[['goblin',12,8]]),[k,r,g]=S.heroes;fall(r);
  assert(!act(S,{t:'move',h:'h0',x:5,y:8}),'a living ally still takes the hex');assert(act(S,{t:'move',h:'h0',x:6,y:8}));same(at(k),at(r));assert.strictEqual(L.heroAt(S,6,8).id,'h0');assert.strictEqual(L.downAt(S,6,8).id,'h1');apart(S);
  assert(L.occupied(S,6,8)&&!act(S,{t:'move',h:'h2',x:6,y:8}));assert(g.mp===3)});
test('a foe may stop on a body, so a one-hex corridor no longer blocks a fight',()=>{const S=fight(hall,[['knight',4,8],['rogue',6,8]],[['brute',9,8,{hp:400,mhp:400}]]);fall(S.heroes[1]);S.heroes[0].hp=S.heroes[0].mhp=900;
  S.heroes[0].ap=0;assert(act(S,{t:'end'}));const f=S.foes[0];same(at(f),[6,8]);assert(act(S,{t:'end'}));assert.strictEqual(L.hd(f.x,f.y,4,8),1);assert(S.heroes[0].hp<900);apart(S)});
test('Shadowstep onto a body works, onto the living does not',()=>{const S=fight(yard,[['rogue',5,6],['mage',7,6],['knight',8,6]],[['goblin',12,9]]);fall(S.heroes[1]);assert(!skill(S,'h0','step',8,6));assert(skill(S,'h0','step',7,6));same(at(S.heroes[0]),[7,6])});

test('Revive lifts a body under a foe, an ally or the reviver, to the nearest free hex on the party’s side',()=>{
  let S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',4,8]],[['goblin',6,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));let r=S.heroes[1];assert(!r.down);same(at(r),[3,8],'not behind the foe at 7,8');assert.strictEqual(r.hp,Math.ceil(r.mhp*.3));apart(S);
  S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[7,8]);apart(S);
  S=fight(hall,[['knight',6,8],['rogue',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[5,8],'ties go to the lowest index');apart(S);
  S=fight(hall,[['knight',5,8],['rogue',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[6,8],'a free hex is kept');
  S=fight(row(8,5,7),[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',7,8]]);fall(S.heroes[1]);S.heroes[2].x=5;S.heroes[0].x=6;assert(skill(S,'h0','revive',6,8));assert(S.heroes[1].down&&S.heroes[1].hp===0,'no free floor at all: stays down');apart(S)});
test('Mend: the wounded living hero first, then the body below; a foe on top does not shield it',()=>{const S=fight(yard,[['cleric',5,6],['knight',7,6],['rogue',7,6]],[['goblin',12,9]]),[c,k,r]=S.heroes;fall(r);k.hp=10;
  assert(skill(S,'h0','mend',7,6));assert.strictEqual(k.hp,19);assert(r.down);delete c.cd.mend;k.hp=k.mhp;assert(skill(S,'h0','mend',7,6));assert(!r.down&&r.hp===9);assert.notDeepStrictEqual(at(r),at(k));apart(S);
  fall(r);[r.x,r.y]=[8,6];[S.foes[0].x,S.foes[0].y]=[8,6];delete c.cd.mend;c.ap=1;assert(skill(S,'h0','mend',8,6));assert(!r.down);apart(S)});
test('Prayer, the end of a fight and a shrine raise a pile of bodies on separate hexes, the same on every client',()=>{
  const pile=()=>{const S=fight(yard,['cleric','knight','rogue','mage','ranger','warlock'].map(c=>[c,7,6]),[['goblin',12,9,{hp:1}]]);S.heroes.slice(1).forEach(fall);return S};
  let A=pile(),B=plain(A);for(const S of[A,B]){assert(skill(S,'h0','prayer',7,6));assert(S.heroes.every(h=>!h.down&&h.hp>0));apart(S)}same(A,B);
  A=pile();[A.heroes[0].x,A.heroes[0].y]=[11,9];assert(skill(A,'h0','smite',12,9));assert.strictEqual(A.mode,'explore');assert(A.heroes.every(h=>!h.down));same(at(A.heroes[1]),[7,6]);apart(A);
  A=pile();A.loot=[{k:'shrine',x:8,y:6}];assert(act(A,{t:'move',h:'h0',x:8,y:6}));assert(A.heroes.every(h=>!h.down));apart(A)});
test('a hero who gets up on a new hex opens the chest there and wakes what they see',()=>{
  let S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);S.loot=[{k:'chest',x:7,y:8}];assert(skill(S,'h0','revive',6,8));assert(S.loot[0].used&&S.found&&S.found.h==='h1');apart(S);
  // Two rooms and a bend: only the fallen hero's hex looks at the sleeper
  S=fight([...row(8,2,6),...row(8,2,2),[6,7],[7,6],[7,5],[8,4],[8,3]],[['knight',3,8],['rogue',7,5]],[['goblin',2,8,{hp:1}],['goblin',8,3,{awake:false,g:2}]]);fall(S.heroes[1]);S.seen='0'.repeat(W*H);S.seen=S.seen.split('').map((c,i)=>i===I(2,8)?'1':c).join('');
  assert(skill(S,'h0','strike',2,8));assert(!S.heroes[1].down);assert(S.foes[0].awake,'the sleeper is seen');assert.strictEqual(S.mode,'combat');assert.strictEqual(S.heroes[1].ap,2);assert.strictEqual(S.seen[I(8,3)],'1')});
test('descending lifts everyone onto their own hex',()=>{const S=fight(yard,[['knight',7,6],['rogue',7,6],['mage',7,6]]);S.mode='explore';fall(S.heroes[1]);fall(S.heroes[2]);S.loot=[{k:'stairs',x:7,y:6}];assert(act(S,{t:'descend',h:'h0'}));assert(S.heroes.every(h=>!h.down&&h.hp>0));apart(S)});

test('foes rest as a group: guards stay up while one of them sees a hero, or beside the boss',()=>{const far=row(8,2,24),o={hp:60,mhp:60};let S=fight(far,[['knight',3,8]],[['goblin',22,8],['goblin',24,8]]);act(S,{t:'end'});assert.strictEqual(S.mode,'explore','all out of sight: the fight ends');
  S=fight(far,[['knight',3,8]],[['goblin',5,8],['goblin',24,8]]);act(S,{t:'end'});assert(S.foes.every(f=>f.awake));S=fight(far,[['knight',3,8]],[['warden',24,8,o],['goblin',22,8]]);act(S,{t:'end'});assert(S.foes.every(f=>f.awake))});

test('End turn question: asks only when a hero can still do something',()=>{const ask=(S,i)=>L.canStill(S,S.heroes[i||0]);
  let S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);assert(ask(S),'AP and movement left');S.heroes[0].mp=0;assert(!ask(S),'nothing in reach');S.heroes[0].ap=0;S.heroes[0].mp=3;assert(!ask(S),'no AP');
  S=fight(yard,[['knight',5,6]],[['goblin',6,6]]);S.heroes[0].mp=0;assert(ask(S));S.heroes[0].cd={bash:1,hold:1};assert(ask(S));S.foes[0].x=9;assert(!ask(S));
  S=fight(yard,[['cleric',5,6],['rogue',6,6]],[['goblin',12,9]]);S.heroes[0].mp=0;assert(!L.useful(S,S.heroes[0],'mend')&&!L.useful(S,S.heroes[0],'prayer')&&!ask(S),'everyone is well');S.heroes[1].hp=3;assert(L.useful(S,S.heroes[0],'mend')&&L.useful(S,S.heroes[0],'prayer')&&ask(S));
  fall(S.heroes[1]);assert(L.useful(S,S.heroes[0],'revive'));assert(!ask(S,1),'the fallen never ask');
  S=fight(yard,[['mage',5,6]],[['goblin',12,9]]);S.heroes[0].mp=0;assert(!L.useful(S,S.heroes[0],'fireball'),'an empty area is no use');S.foes[0].x=10;S.foes[0].y=6;assert(L.useful(S,S.heroes[0],'fireball')&&!L.useful(S,S.heroes[0],'nova'));
  S=fight([[5,6]],[['knight',5,6]],[['goblin',12,9]]);assert(!ask(S),'walled in');S.mode='explore';assert(!ask(S))});
test('a lone hero gets 3 AP a round and the flank bonus, a party does not',()=>{let S=fight(yard,[['rogue',5,6]],[['goblin',6,6]]);S.mode='explore';S.foes[0].awake=false;assert(act(S,{t:'move',h:'h0',x:4,y:6}));assert.strictEqual(S.mode,'combat');assert.strictEqual(S.heroes[0].ap,3);
  S=fight(yard,[['rogue',5,6]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));assert.strictEqual(S.foes[0].hp,60-5-2-3);act(S,{t:'end'});assert.strictEqual(S.heroes[0].ap,3);
  S=fight(yard,[['rogue',5,6],['knight',12,9]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));assert.strictEqual(S.foes[0].hp,60-5-2);act(S,{t:'end'});assert.strictEqual(S.heroes[0].ap,2)});
test('shamans tire, so no fight can be healed forever',()=>{const heal=round=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6,{hp:20}],['shaman',8,6]]);S.round=round;act(S,{t:'end'});return S.foes[0].hp-20};assert.strictEqual(heal(1),6);assert.strictEqual(heal(16),4);assert.strictEqual(heal(48),0)});
test('only players with a living hero can end a turn or call the round',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';const b=JSON.stringify(S);
  assert(!L.apply(S,'stranger',{t:'end'})&&!L.apply(S,'stranger',{t:'force'})&&!L.apply(S,'p1',{t:'force'}));same(JSON.parse(b),S);assert(act(S,{t:'end'}));assert.strictEqual(S.round,1,'still waiting for p1');assert(act(S,{t:'force'}));assert.strictEqual(S.round,2)});
test('a round left to a player who is gone can be called by any member after two minutes, and then no longer waits for them',()=>{const IDLE=120000,set=()=>{const S=fight(yard,[['knight',5,6],['mage',5,7],['rogue',4,6]],[['goblin',12,9]]);S.heroes[1].owner='p1';S.heroes[2].owner='p2';S.at=1e12;return S},force=(S,u,ms,r)=>L.apply(S,u,{t:'force',now:S.at+ms,...(r==null?{}:{r})});
  // only p1's mage stands, and p1 has left
  let S=set();fall(S.heroes[0]);fall(S.heroes[2]);const b=JSON.stringify(S);for(const now of[undefined,null,NaN,'9e15',S.at,S.at+IDLE-1])assert(!act(S,{t:'force',now}));assert(!act(S,{t:'end'})&&!force(S,'stranger',IDLE*9)&&!force(S,'p0',IDLE,7));assert.strictEqual(JSON.stringify(S),b);
  assert(force(S,'p0',IDLE,1));assert.strictEqual(S.round,2);same(S.away,{p1:true});assert(S.log.some(l=>l.t.includes('H1: away')));S.at+=1000;assert(force(S,'p2',5),'no second wait');assert.strictEqual(S.round,3);assert(!force(S,'stranger',IDLE));
  const P=L.paths(S,S.heroes[1]),k=P.d.findIndex((d,i)=>d===1&&L.canEnd(S,i%W,i/W|0,S.heroes[1]));assert(L.apply(S,'p1',{t:'move',h:'h1',x:k%W,y:k/W|0}));same(S.away,{},'back in the game');assert(!force(S,'p0',5));
  // a standing player still has to end their own turn first, and a quick call marks nobody away
  S=set();assert(!force(S,'p0',IDLE*9));assert(act(S,{t:'end'}));assert(force(S,'p0',30000));same(S.away,{});assert(act(S,{t:'end'}));assert(force(S,'p0',IDLE));same(S.away,{p1:true,p2:true});
  // from then on the round ends with the turns of those who are here
  assert.strictEqual(S.round,3);assert(act(S,{t:'end'}));assert.strictEqual(S.round,4);assert(L.apply(S,'p2',{t:'end'}));assert.strictEqual(S.round,4,'p0 is here and has not ended');assert(act(S,{t:'end'}));assert.strictEqual(S.round,5);
  S.phase='lost';assert(act(S,{t:'lobby'}));assert(act(S,{t:'start'}));same(S.away,{},'a new run starts with everyone')});
test('a click on a round that is over does nothing, and old or odd saves get the online fields',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);assert(!act(S,{t:'end',r:2})&&S.round===1&&act(S,{t:'end',r:1})&&S.round===2);
  for(const bad of[undefined,null,7,'x',[1]]){const o=plain(S);for(const k of['at','f','did','away'])bad===undefined?delete o[k]:o[k]=k==='at'||k==='f'?'x':bad;const T=L.loadState(o);assert(T);same([T.at,T.f,T.away],[0,0,{}]);assert(Array.isArray(T.did)&&T.did.every(x=>typeof x==='string'))}});
test('the Warden calls servants every third round',()=>{const S=fight(yard,[['knight',4,4]],[['warden',11,8,{hp:900,mhp:900}]]);S.heroes[0].hp=S.heroes[0].mhp=900;for(let k=0;k<3;k++){assert.strictEqual(S.foes.length,1);act(S,{t:'end'})}assert.strictEqual(S.foes.filter(f=>f.kind==='goblin').length,2);apart(S)});
test('the lobby count matches the foes in rooms',()=>{for(const n of[1,3,6]){let r=0,f=0;for(let s=1;s<=300;s++){const S=L.newState('t','p');for(let i=0;i<n;i++)L.apply(S,'p',{t:'add',cls:'knight',name:'a'});S.phase='play';S.seed=s*7717;L.populate(S);r+=new Set(S.foes.map(x=>x.g)).size;f+=S.foes.length}assert(Math.abs(f/r-L.roomFoes(n))<.6,`${n} heroes: ${f/r} against ${L.roomFoes(n)}`)}});
console.log('PASS: fallen heroes, resting foes, lone heroes, players who leave and the End turn question');

// Rules test for fallen heroes, resting foes, small parties, giving up, who may remove whom, the End turn question, elite foes and what the foe card says. Usage: node tests/rules.js   (exits non-zero on the first failure)
const assert=require('assert');const L=require('./logic.js');const {W,H,I}=L;
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)};
let seed=5000;
// A fight on a hand-made map: floor is a list of hexes, heroes are [class,x,y] owned by p0, foes are [kind,x,y,more]
function fight(floor,heroes,foes){const S=L.newState('t','p0');heroes.forEach(([c],i)=>L.apply(S,'p0',{t:'add',cls:c,name:'H'+i}));assert(L.apply(S,'p0',{t:'start'}));
  S.seed=S.lseed=S.useed=++seed;S.loot=[];S.traps=[];S.vault=S.haven=-1;const m=L.mapOf(S);delete m.lc;delete m.vc;m.t.fill(0);floor.forEach(([x,y])=>m.t[I(x,y)]=1);S.seen='1'.repeat(W*H);
  S.heroes.forEach((h,i)=>Object.assign(h,{id:'h'+i,x:heroes[i][1],y:heroes[i][2],ap:2,mp:h.mv,cd:{},st:{}}));
  S.foes=(foes||[]).map(([kind,x,y,o],i)=>({id:'f'+i,kind,x,y,hp:60,mhp:60,dmg:1,arm:0,awake:true,g:1,st:{},...o}));S.mode='combat';S.round=1;S.ready={};return S}
const fall=h=>Object.assign(h,{down:true,hp:0,ap:0,mp:0}),at=h=>[h.x,h.y];
const row=(y,a,b)=>Array.from({length:b-a+1},(_,i)=>[a+i,y]),hall=row(8,2,12),yard=[4,5,6,7,8,9].flatMap(y=>row(y,4,12));
const act=(S,a)=>L.apply(S,'p0',a),skill=(S,h,s,x,y)=>act(S,{t:'skill',h,s,x,y});
const bend=()=>{const S=fight([...row(8,2,6),[6,7],[7,6],[7,5],[8,4],[8,3]],[['knight',3,8],['rogue',7,5]],[['goblin',2,8,{hp:1}],['goblin',8,3,{awake:false,g:2}]]);fall(S.heroes[1]);S.seen=S.seen.split('').map((c,i)=>i===I(8,3)?'0':c).join('');return S};
const apart=S=>{const k=[...S.heroes.filter(h=>!h.down),...S.foes].map(u=>I(u.x,u.y));assert.strictEqual(new Set(k).size,k.length,'two living units share a hex')};

test('a living hero may stop on a body, and is the one found there',()=>{const S=fight(hall,[['knight',4,8],['rogue',6,8],['mage',5,8]],[['goblin',12,8]]),[k,r,g]=S.heroes;fall(r);
  assert(!act(S,{t:'move',h:'h0',x:5,y:8}),'a living ally still takes the hex');assert(act(S,{t:'move',h:'h0',x:6,y:8}));same(at(k),at(r));assert.strictEqual(L.heroAt(S,6,8).id,'h0');assert.strictEqual(L.downAt(S,6,8).id,'h1');apart(S);
  assert(L.occupied(S,6,8)&&!act(S,{t:'move',h:'h2',x:6,y:8}));assert(g.mp===3)});
test('a foe may stop on a body, so a one-hex corridor no longer blocks a fight',()=>{const S=fight(hall,[['knight',4,8],['rogue',6,8]],[['brute',9,8,{hp:400,mhp:400}]]);fall(S.heroes[1]);S.heroes[0].hp=S.heroes[0].mhp=900;
  S.heroes[0].ap=0;assert(act(S,{t:'end'}));const f=S.foes[0];same(at(f),[6,8]);assert(act(S,{t:'end'}));assert.strictEqual(L.hd(f.x,f.y,4,8),1);assert(S.heroes[0].hp<900);apart(S)});
test('Shadowstep onto a body works, onto the living does not',()=>{const S=fight(yard,[['rogue',5,6],['mage',7,6],['knight',8,6]],[['goblin',12,9]]);fall(S.heroes[1]);assert(!skill(S,'h0','step',8,6));assert(skill(S,'h0','step',7,6));same(at(S.heroes[0]),[7,6])});

test('Shadowstep and area skills never aim at a wall, not even one in sight',()=>{const S=fight(yard,[['rogue',5,6],['mage',6,7]],[['goblin',12,9]]),m=L.mapOf(S),seen=[];
  for(const[h,id]of[[S.heroes[0],'step'],[S.heroes[1],'fireball']])for(const[x,y]of L.cellsWithin(h.x,h.y,L.skRange(h,L.skOf(h,id))))if(x>=0&&y>=0&&x<W&&y<H&&!m.t[I(x,y)]){if(L.sees(m,h.x,h.y,x,y))seen.push([h,id,x,y]);assert(!L.validTarget(S,h,id,x,y),id+' '+x+','+y)}
  assert(seen.length>5,'walls in sight: '+seen.length);const b=JSON.stringify(S);for(const[h,id,x,y]of seen)assert(!skill(S,h.id,id,x,y));assert.strictEqual(JSON.stringify(S),b)});
test('Revive lifts a body under a foe, an ally or the reviver, to the nearest free hex on the party’s side',()=>{
  let S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',4,8]],[['goblin',6,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));let r=S.heroes[1];assert(!r.down);same(at(r),[3,8],'not behind the foe at 7,8');assert.strictEqual(r.hp,Math.ceil(r.mhp*.3));apart(S);
  S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[7,8]);apart(S);
  S=fight(hall,[['knight',6,8],['rogue',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[5,8],'ties go to the lowest index');apart(S);
  S=fight(hall,[['knight',5,8],['rogue',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[6,8],'a free hex is kept');
  S=fight(row(8,5,7),[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',7,8]]);fall(S.heroes[1]);S.heroes[2].x=5;S.heroes[0].x=6;assert(!L.validTarget(S,S.heroes[0],'revive',6,8)&&!L.useful(S,S.heroes[0],'revive'),'no free floor at all: nothing to lift');const was=plain(S);assert(!skill(S,'h0','revive',6,8));same(S,was,'refused, so no AP or cooldown is spent');apart(S)});
test('Revive says who is back on their feet',()=>{const S=fight(hall,[['knight',5,8],['rogue',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));assert(!S.heroes[1].down);assert(S.log.some(l=>l.t==='H1 is back on their feet.'),S.log.map(l=>l.t).join(' | '))});
test('a body with no free floor to get up on: Mend is refused, Prayer heals the others and says nothing of it getting up',()=>{
  const S=fight(row(8,5,7),[['cleric',6,8],['rogue',6,8],['knight',5,8]],[['goblin',7,8]]),[c,r,k]=S.heroes;fall(r);k.hp=10;
  assert(!L.validTarget(S,c,'mend',6,8),'Mend on the healer’s own hex finds the body below, which can’t get up');assert(L.validTarget(S,c,'mend',5,8));const was=plain(S);assert(!skill(S,'h0','mend',6,8));same(S,was);
  assert(skill(S,'h0','prayer',6,8));assert(r.down&&r.hp===0,'still down');assert.strictEqual(k.hp,16);assert(!S.log.some(l=>/back on their feet/.test(l.t)),S.log.map(l=>l.t).join(' | '));apart(S);
  // With room it gets up as before, and says so
  const T=fight(row(8,4,7),[['cleric',6,8],['rogue',6,8],['knight',5,8]],[['goblin',7,8]]);fall(T.heroes[1]);assert(skill(T,'h0','prayer',6,8));assert(!T.heroes[1].down);same(at(T.heroes[1]),[4,8]);assert(T.log.some(l=>l.t==='H1 is back on their feet.'));apart(T)});
test('Mend: the wounded living hero first, then the body below; a foe on top does not shield it',()=>{const S=fight(yard,[['cleric',5,6],['knight',7,6],['rogue',7,6]],[['goblin',12,9]]),[c,k,r]=S.heroes;fall(r);k.hp=10;
  assert(skill(S,'h0','mend',7,6));assert.strictEqual(k.hp,19);assert(r.down);delete c.cd.mend;k.hp=k.mhp;assert(skill(S,'h0','mend',7,6));assert(!r.down&&r.hp===9);assert.notDeepStrictEqual(at(r),at(k));apart(S);
  fall(r);[r.x,r.y]=[8,6];[S.foes[0].x,S.foes[0].y]=[8,6];delete c.cd.mend;c.ap=1;assert(skill(S,'h0','mend',8,6));assert(!r.down);apart(S)});
test('Prayer reaches allies at its full reach, and not one a step further',()=>{const S=fight(row(8,2,14),[['cleric',3,8],['knight',3,8],['rogue',3,8]],[['goblin',14,8]]),[c,k,r]=S.heroes,a=L.skOf(c,'prayer').aoe;
  k.x=3+a;r.x=4+a;S.heroes.forEach(h=>h.hp=5);assert(skill(S,'h0','prayer',3,8));assert(c.hp>5&&k.hp>5,'within '+a);assert.strictEqual(r.hp,5,'one step further')});
test('Prayer, the end of a fight and a shrine raise a pile of bodies on separate hexes, the same on every client',()=>{
  const pile=()=>{const S=fight(yard,['cleric','knight','rogue','mage','ranger','warlock'].map(c=>[c,7,6]),[['goblin',12,9,{hp:1}]]);S.heroes.slice(1).forEach(fall);return S};
  let A=pile(),B=plain(A);for(const S of[A,B]){assert(skill(S,'h0','prayer',7,6));assert(S.heroes.every(h=>!h.down&&h.hp>0));apart(S)}same(A,B);
  A=pile();[A.heroes[0].x,A.heroes[0].y]=[11,9];assert(skill(A,'h0','smite',12,9));assert.strictEqual(A.mode,'explore');assert(A.heroes.every(h=>!h.down));same(at(A.heroes[1]),[7,6]);apart(A);
  A=pile();A.loot=[{k:'shrine',x:8,y:6}];assert(act(A,{t:'move',h:'h0',x:8,y:6}));assert(A.heroes.every(h=>!h.down));apart(A)});
test('a hero who gets up on a new hex opens the chest there and wakes what they see',()=>{
  let S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',12,8]]);fall(S.heroes[1]);S.loot=[{k:'chest',x:7,y:8}];assert(skill(S,'h0','revive',6,8));assert(S.loot[0].used&&S.found&&S.found.h==='h1');apart(S);
  // Two rooms and a bend: only the fallen hero's hex looks at the sleeper. A shrine in the middle of a fight lifts them right there
  S=bend();S.loot=[{k:'shrine',x:4,y:8}];assert(act(S,{t:'move',h:'h0',x:4,y:8}));assert(!S.heroes[1].down);same(at(S.heroes[1]),[7,5]);assert(S.foes[1].awake,'the sleeper is seen');assert.strictEqual(S.mode,'combat');assert.strictEqual(S.seen[I(8,3)],'1')});
test('descending lifts everyone onto their own hex',()=>{const S=fight(yard,[['knight',7,6],['rogue',7,6],['mage',7,6]]);S.mode='explore';fall(S.heroes[1]);fall(S.heroes[2]);S.loot=[{k:'stairs',x:7,y:6}];assert(act(S,{t:'descend',h:'h0'}));assert(S.heroes.every(h=>!h.down&&h.hp>0));apart(S)});

test('foes rest as a group: guards stay up while one of them sees a hero, or beside the boss',()=>{const far=row(8,2,24),o={hp:60,mhp:60};let S=fight(far,[['knight',3,8]],[['goblin',22,8],['goblin',24,8]]);act(S,{t:'end'});assert.strictEqual(S.mode,'explore','all out of sight: the fight ends');
  S=fight(far,[['knight',3,8]],[['goblin',5,8],['goblin',24,8]]);act(S,{t:'end'});assert(S.foes.every(f=>f.awake));S=fight(far,[['knight',3,8]],[['warden',24,8,o],['goblin',22,8]]);act(S,{t:'end'});assert(S.foes.every(f=>f.awake))});

// A fight the party has run from: the rogue lies at 4,8 among goblins and the others are over 12 steps away. more: changes to the state before the round ends
const FOES=[['goblin',3,8],['goblin',5,8]],flee=(floor,heroes,foes,more)=>{const S=fight(floor,heroes,foes||FOES);fall(S.heroes[0]);if(more)more(S);const T=plain(S);assert(act(S,{t:'end'}));assert(act(T,{t:'end'}));same(S,T,'every client agrees');apart(S);return S};
const lane=row(8,2,24),calm=S=>{assert.strictEqual(S.mode,'explore');assert(S.heroes.every(h=>!h.down&&h.hp>0),'everyone stands');assert(S.foes.every(f=>!f.awake),'nobody is woken')},carried=S=>S.log.filter(l=>/carried/.test(l.t));
test('a walk that wakes a sleeper stops on the first hex that sees it, with others in the party too',()=>{
  for(const mates of[[],[['mage',3,8]],[['mage',3,8],['rogue',2,7]]]){const S=fight([...lane,[2,7]],[['knight',2,8],...mates],[['goblin',24,8,{awake:false,g:2}]]),h=S.heroes[0];S.mode='explore';
    assert(act(S,{t:'move',h:'h0',x:21,y:8}));assert.strictEqual(S.mode,'combat');same(at(h),[24-L.sight(h),8],mates.length+' others');apart(S)}});
test('a walk that wakes a sleeper from another hero’s hex stops on the free hex before it',()=>{const far=u=>L.sight({cls:L.UP[u].cls,up:[u],eq:{}}),u=Object.keys(L.UP).filter(u=>L.UP[u].cls).sort((a,b)=>far(b)-far(a))[0];
  const S=fight(lane,[[L.UP[u].cls,2,8],['knight',2,8]],[['goblin',24,8,{awake:false,g:2}]]),[h,k]=S.heroes;h.up=[u];const r=L.sight(h);assert(r>L.sight(k),'the walker sees further than the one standing there');k.x=24-r;S.mode='explore';
  assert(act(S,{t:'move',h:'h0',x:21,y:8}));assert.strictEqual(S.mode,'combat');same(at(h),[23-r,8]);apart(S)});
test('running from a fight: the party carries its fallen along instead of leaving them to get up among the foes',()=>{
  let S=flee(lane,[['rogue',4,8],['knight',20,8]]);calm(S);same(at(S.heroes[0]),[19,8],'beside the knight, ties go to the lowest index');assert.strictEqual(S.heroes[0].hp,Math.ceil(S.heroes[0].mhp*.25));same(at(S.heroes[1]),[20,8]);same(carried(S).map(l=>l.t),['The party carried H0 along, away from the sleeping foes.']);assert(!S.log.some(l=>/Combat begins/.test(l.t)&&S.log.indexOf(l)>1));
  assert(act(S,{t:'move',h:'h0',x:21,y:8}),'they can walk on');calm(S);
  S=flee(lane,[['rogue',4,8],['knight',20,8],['mage',4,8],['cleric',5,8]],FOES,S=>{fall(S.heroes[2]);fall(S.heroes[3])});calm(S);same(S.heroes.map(at),[[19,8],[20,8],[21,8],[18,8]]);same(carried(S).map(l=>l.t),['The party carried H0, H2 and H3 along, away from the sleeping foes.'])});
test('where the carried are set down: not in sight of a sleeper, on a rune, or on a chest, a shrine or the stairs, unless nothing else is left',()=>{const R=[['rogue',4,8],['knight',20,8]],put=f=>at(flee(lane,R,FOES,f).heroes[0]);
  same(put(S=>S.traps=[I(19,8)]),[21,8]);same(put(S=>S.traps=[I(19,8),I(21,8)]),[18,8]);for(const k of['chest','shrine','stairs'])same(put(S=>S.loot=[{k,x:19,y:8},{k,x:21,y:8}]),[18,8],k);same(put(S=>S.loot=[{k:'chest',x:19,y:8,used:true}]),[19,8],'an empty chest is in nobody’s way');
  // No way out but onto the chest: better than among the foes
  let S=flee([...row(8,2,5),...row(8,20,21)],R,FOES,S=>S.loot=[{k:'chest',x:21,y:8}]);calm(S);same(at(S.heroes[0]),[21,8]);assert(S.loot[0].used);
  // Another group sleeps up a side passage. Of the hexes near the knight only 20,8 looks at it
  for(const[end,want]of[[22,22],[21,19]]){S=flee([...row(8,2,end),[19,7],[19,6],[18,5],[18,4]],[['rogue',4,8],['knight',21,8]],[...FOES,['brute',18,4,{awake:false,g:2}]]);calm(S);same(at(S.heroes[0]),[want,8])}
  // Sleepers in niches along the way see every hex near the knight. A hidden one up to 12 steps off is worth the walk, one at 13 is not: then the nearest will do, and the fight starts again
  const niches=xs=>flee([...row(8,2,24),[24,7],...xs.map(x=>[x,7])],[['rogue',4,8],['knight',24,7]],[...FOES,...xs.map((x,i)=>['brute',x,7,{awake:false,g:2+i}])]);
  S=niches([15,18,22]);calm(S);same(at(S.heroes[0]),[13,8]);assert.strictEqual(carried(S).length,1);S=niches([14,18,22]);same(at(S.heroes[0]),[24,8]);assert(!S.heroes[0].down&&S.mode==='combat');same(carried(S),[],'not brought to safety, so the log does not claim it');
  // Floor nobody has seen yet is no place for them
  same(put(S=>S.seen=S.seen.split('').map((c,i)=>i===I(19,8)?'0':c).join('')),[21,8])});
test('a sleeper on its last hit point still sees: nobody is set down in its sight',()=>{
  const S=flee([...row(8,2,22),[19,7],[19,6],[18,5],[18,4]],[['rogue',4,8],['knight',21,8]],[...FOES,['brute',18,4,{awake:false,g:2,hp:1}]]);calm(S);same(at(S.heroes[0]),[22,8],'20,8 looks at it')});
test('any hero still standing can be the one who carries, and with no room near them the fallen get up where they lie',()=>{
  // 24,8 is an island of one hex. Whoever stands there has no room, the other one has
  for(const[a,b]of[[24,20],[20,24]]){const S=flee([...row(8,2,5),...row(8,18,20),[24,8]],[['rogue',4,8],['knight',a,8],['mage',b,8]]);calm(S);same(at(S.heroes[0]),[19,8]);assert.strictEqual(carried(S).length,1)}
  // Nothing but the island: no hex to be carried to. As before, they get up among the foes and the fight goes on
  let S=flee([...row(8,2,5),[24,8]],[['rogue',4,8],['knight',24,8]]);assert(!S.heroes[0].down&&S.heroes[0].hp>0);same(at(S.heroes[0]),[4,8]);assert.strictEqual(S.mode,'combat');same(carried(S),[],'nobody moved');
  // Room for one: only the one who made it is named
  S=flee([...row(8,2,5),...row(8,23,24)],[['rogue',4,8],['knight',24,8],['mage',2,8]],FOES,S=>fall(S.heroes[2]));same(S.heroes.map(at),[[23,8],[24,8],[2,8]]);assert(S.heroes.every(h=>!h.down));same(carried(S).map(l=>l.t),['The party carried H0 along, away from the sleeping foes.'])});
test('a sleeper on its last hit point still bars the way: the fallen are not carried past it',()=>{
  const S=flee([...row(8,2,5),...row(8,22,24)],[['rogue',4,8],['knight',24,8]],[...FOES,['goblin',23,8,{awake:false,g:2,hp:1}]]);same(at(S.heroes[0]),[4,8],'not at 22,8 behind it');assert(!S.heroes[0].down);assert.strictEqual(S.mode,'combat');same(carried(S),[])});
test('two bodies on the one free hex left: the first gets up there, the other stays down',()=>{
  const S=flee([...row(8,4,5),[24,8]],[['rogue',4,8],['knight',24,8],['mage',4,8]],[['goblin',5,8]],S=>fall(S.heroes[2])),[r,,m]=S.heroes;assert(!r.down);same(at(r),[4,8]);assert(m.down&&m.hp===0,'nowhere to get up');same(at(m),[4,8]);assert.strictEqual(S.mode,'combat')});
test('a crowd: five carried at once stand on five hexes near the last one up',()=>{const S=flee([...row(8,2,18),...[6,7,8,9,10].flatMap(y=>row(y,19,23))],['rogue','knight','mage','cleric','ranger','warlock'].map((c,i)=>[c,i===1?21:4,8]),FOES,S=>S.heroes.forEach((h,i)=>{if(i!==1)fall(h)}));calm(S);S.heroes.forEach((h,i)=>{if(i!==1)assert.strictEqual(L.hd(h.x,h.y,21,8),1)});assert.strictEqual(carried(S).length,1);
  const T=flee(lane,['rogue','knight','mage','cleric','ranger','warlock'].map((c,i)=>[c,i===1?24:4,8]),FOES,S=>S.heroes.forEach((h,i)=>{if(i!==1)fall(h)}));calm(T);same(T.heroes.map(h=>h.x).sort(),[19,20,21,22,23,24],'in single file')});
test('running away on real floors: nobody is woken, nothing is opened, and no rune is stood on',()=>{const {check}=require('./bot.js')(L);let n=0;for(let s=1;s<=240;s++){const S=L.newState('t','p0'),size=2+s%5;for(let i=0;i<size;i++)L.apply(S,'p0',{t:'add',cls:Object.keys(L.CL)[(s+i)%6],name:'H'+i});assert(L.apply(S,'p0',{t:'start'}));S.seed=S.lseed=S.useed=s*31;S.floor=1+s%3;L.populate(S);
    // All but the last hero lie dead in a far room, the last one is back at the start
    const m=L.mapOf(S),a=S.heroes[size-1],way=L.field(S,[I(a.x,a.y)]),v=new Set(L.seenFrom(m,a.x,a.y,L.sight(a))),f=S.foes.find(f=>S.foes.every(b=>b.g!==f.g||b.kind!=='warden'&&way[I(b.x,b.y)]>12));if(!f||S.foes.some(o=>v.has(I(o.x,o.y))))continue;S.heroes.slice(0,-1).forEach((h,i)=>{[h.x,h.y]=m.rooms[f.g].cells[i];fall(h)});
    S.seen=S.seen.split('').map((_,k)=>way[k]>=0&&way[k]<=way[I(f.x,f.y)]?'1':'0').join('');S.foes.forEach(o=>o.awake=o.g===f.g);S.mode='combat';S.round=1;const loot=plain(S.loot),T=plain(S);assert(act(S,{t:'end'})&&act(T,{t:'end'}));same(S,T);check(S,{t:'end'});calm(S);same(S.loot,loot);assert.strictEqual(carried(S).length,1);S.heroes.forEach(h=>{assert(!L.trapAt(S,h.x,h.y));assert(L.hd(h.x,h.y,a.x,a.y)<=2)});n++}
  console.log(`    ${n} floors`);assert(n>150)});
test('nobody is carried when no foe would see them get up',()=>{
  // All foes dead. A second group asleep out of sight
  let S=fight(lane,[['rogue',4,8],['knight',6,8]],[['goblin',7,8,{hp:1}],['goblin',24,8,{awake:false,g:2}]]);fall(S.heroes[0]);assert(skill(S,'h1','strike',7,8));calm(S);same(at(S.heroes[0]),[4,8]);same(carried(S),[]);
  // The foes followed and dozed off elsewhere, so the body lies out of their sight. One hero is carried, the other gets up where they fell
  S=flee([...lane,...row(3,2,6),[7,4],[7,5],[8,6],[8,7]],[['rogue',4,8],['knight',24,8],['mage',2,3]],FOES,S=>fall(S.heroes[2]));calm(S);same(at(S.heroes[2]),[2,3]);same(at(S.heroes[0]),[23,8]);same(carried(S).map(l=>l.t),['The party carried H0 along, away from the sleeping foes.']);
  // The fight is won, but the body lies in sight of another group
  S=bend();assert(skill(S,'h0','strike',2,8));calm(S);assert.strictEqual(L.hd(...at(S.heroes[1]),3,8),1);assert.strictEqual(carried(S).length,1);
  // While a fight goes on, Revive and Mend lift a hero where they lie, foes or not
  S=fight(lane,[['rogue',4,8],['cleric',5,8]],[['goblin',9,8],['goblin',3,8,{awake:false,g:2}]]);fall(S.heroes[0]);assert(skill(S,'h1','revive',4,8));same(at(S.heroes[0]),[4,8]);assert(S.foes[1].awake);same(carried(S),[])});

test('End turn question: asks only when a hero can still do something',()=>{const ask=(S,i)=>L.canStill(S,S.heroes[i||0]);
  let S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);assert(ask(S),'AP and movement left');S.heroes[0].mp=0;assert(!ask(S),'nothing in reach');S.heroes[0].ap=0;S.heroes[0].mp=3;assert(!ask(S),'no AP');
  S=fight(yard,[['knight',5,6]],[['goblin',6,6]]);S.heroes[0].mp=0;assert(ask(S));S.heroes[0].cd={bash:1,hold:1};assert(ask(S));S.foes[0].x=9;assert(!ask(S));
  S=fight(yard,[['cleric',5,6],['rogue',6,6]],[['goblin',12,9]]);S.heroes[0].mp=0;assert(!L.useful(S,S.heroes[0],'mend')&&!L.useful(S,S.heroes[0],'prayer')&&!ask(S),'everyone is well');S.heroes[1].hp=3;assert(L.useful(S,S.heroes[0],'mend')&&L.useful(S,S.heroes[0],'prayer')&&ask(S));
  fall(S.heroes[1]);assert(L.useful(S,S.heroes[0],'revive'));assert(!ask(S,1),'the fallen never ask');
  S=fight(yard,[['mage',5,6]],[['goblin',12,9]]);S.heroes[0].mp=0;assert(!L.useful(S,S.heroes[0],'fireball'),'an empty area is no use');S.foes[0].x=10;S.foes[0].y=6;assert(L.useful(S,S.heroes[0],'fireball')&&!L.useful(S,S.heroes[0],'nova'));
  S=fight([[5,6]],[['knight',5,6]],[['goblin',12,9]]);assert(!ask(S),'walled in');S.mode='explore';assert(!ask(S))});
test('End turn question: a single step of movement left still counts',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);S.heroes[0].mp=1;assert(L.canStill(S,S.heroes[0]))});
test('a lone hero gets 3 AP a round and the flank bonus, a party does not',()=>{let S=fight(yard,[['rogue',5,6]],[['goblin',6,6]]);S.mode='explore';S.foes[0].awake=false;assert(act(S,{t:'move',h:'h0',x:4,y:6}));assert.strictEqual(S.mode,'combat');assert.strictEqual(S.heroes[0].ap,3);
  S=fight(yard,[['rogue',5,6]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));assert.strictEqual(S.foes[0].hp,60-5-2-3);act(S,{t:'end'});assert.strictEqual(S.heroes[0].ap,3);
  S=fight(yard,[['rogue',5,6],['knight',12,9]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));assert.strictEqual(S.foes[0].hp,60-5-2);act(S,{t:'end'});assert.strictEqual(S.heroes[0].ap,2)});
test('shamans tire, so no fight can be healed forever',()=>{const heal=round=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6,{hp:20}],['shaman',8,6]]);S.round=round;act(S,{t:'end'});return S.foes[0].hp-20};assert.strictEqual(heal(1),6);assert.strictEqual(heal(16),4);assert.strictEqual(heal(48),0)});
test('a shaman mends only a hurt foe: beside unhurt ones it shoots',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',9,6],['shaman',8,6]]),s=S.foes[1];assert.strictEqual(L.intent(S,s).k,'go');
  act(S,{t:'end'});const t=S.log.map(l=>l.t);assert(t.includes('Goblin shaman shoots H0.'),t.join(' | '));assert(!t.some(l=>/ mends /.test(l)))});
test('a foe goes for the nearest hero, or for one a step further who has far less health left',()=>{
  const goes=(a,b)=>{const S=fight(hall,[['knight',7,8],['mage',10,8]],[['goblin',8,8]]);S.heroes[0].hp=a;S.heroes[1].hp=b;return L.intent(S,S.foes[0]).at.n};
  assert.strictEqual(goes(38,22),'H0','both unhurt: the nearer one');assert.strictEqual(goes(19,2),'H0','half health one step away beats a tenth two steps away');assert.strictEqual(goes(38,2),'H1','unhurt one step away does not')});
test('Hold the line draws foes from as far as its text says, and no further',()=>{const n=+/within (\d+)/.exec(L.skTxt(L.mkHero('a','x','knight'),'hold'))[1];
  const goes=d=>{const S=fight(lane,[['knight',4,8],['mage',5+d,8]],[['goblin',4+d,8]]);S.heroes[1].hp=1;assert(skill(S,'h0','hold',4,8));return L.intent(S,S.foes[0]).at.n};
  assert.strictEqual(goes(n),'H0','within '+n);assert.strictEqual(goes(n+1),'H1','one step further')});
test('only players with a living hero can end a turn or call the round',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';const b=JSON.stringify(S);
  assert(!L.apply(S,'stranger',{t:'end'})&&!L.apply(S,'stranger',{t:'force'})&&!L.apply(S,'p1',{t:'force'}));same(JSON.parse(b),S);assert(act(S,{t:'end'}));assert.strictEqual(S.round,1,'still waiting for p1');assert(act(S,{t:'force'}));assert.strictEqual(S.round,2)});
test('a run lost in a fight has no more rounds: End turn and a called round are refused',()=>{const S=fight(hall,[['mage',5,8]],[['goblin',6,8,{dmg:99}]]);act(S,{t:'end'});same([S.phase,S.mode],['lost','combat']);S.at=1e12;const b=JSON.stringify(S);
  for(const a of[{t:'end'},{t:'force'},{t:'force',now:S.at+120000}])assert(!act(S,a),JSON.stringify(a));assert.strictEqual(JSON.stringify(S),b)});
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
// Who may leave what behind
test('giving up: a solo run goes back to the party room as after a lost one, an online run does not',()=>{const solo=()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',6,6]]);S.solo=true;return S},bare=S=>{const{rev,round,seed,lseed,useed,tf,...o}=plain(S);return o};
  const worn=S=>{const h=S.heroes[0];L.wear(h,'armor',L.genItem(L.rng(5),1,{id:'a',slot:'armor',min:1}));Object.assign(h,{lvl:3,up:['tough'],pick:['power'],due:1,hp:4,cd:{bash:2},st:{poison:2,pd:2}});fall(S.heroes[1]);S.bag=[L.genItem(L.rng(6),1,{id:'b'})];S.found={n:1,h:'h0',items:[],eq:[],lost:[]};S.traps=[I(8,8)];return S};
  for(const mode of['combat','explore']){const S=worn(solo());S.mode=mode;const T=plain(S);T.phase='lost';assert(L.apply(S,'solo',{t:'lobby'})&&L.apply(T,'solo',{t:'lobby'}));same(bare(S),bare(T));assert.strictEqual(S.phase,'lobby');same(S.heroes.map(h=>[h.id,h.name,h.cls,h.lvl,h.hp===h.mhp,h.down,h.up,h.pick,h.due,Object.values(h.eq)]),[['h0','H0','knight'],['h1','H1','mage']].map(a=>[...a,1,true,false,[],[],0,[null,null,null]]));same([S.bag,S.found,S.foes],[[],null,[]]);
    assert(act(S,{t:'start'})&&S.phase==='play'&&S.floor===1)}
  // A party, also one whose data claims to be a solo game, as it arrives on every other page
  for(const fake of[false,true]){const S=worn(solo());if(!fake)delete S.solo;const T=fake?L.loadState(plain(S)):S,b=JSON.stringify(T);for(const a of[{t:'lobby'},{t:'lobby',solo:true}])assert(!act(T,a));assert.strictEqual(JSON.stringify(T),b);T.phase='won';assert(act(T,{t:'lobby'}),'a run that is over goes on as before')}});
// ann started the party. She and bob have two heroes each, cat has one
const room=()=>{const S=L.newState('t','ann');for(const[o,n]of[['ann','A1'],['bob','B1'],['cat','C1'],['bob','B2'],['ann','A2']])assert(L.apply(S,o,{t:'add',cls:'knight',name:n}));return S},names=S=>S.heroes.map(h=>h.name).join(' '),byName=(S,n)=>S.heroes.find(h=>h.name===n).id;
test('in the party room the player who started the party removes any hero, the others only their own',()=>{let S=room();const b=JSON.stringify(S);
  for(const[u,n]of[['bob','A1'],['bob','C1'],['cat','B1'],['dan','A1'],['',"A1"],[undefined,'A1'],[null,'A1']])assert(!L.apply(S,u,{t:'rm',id:byName(S,n),by:'bob',owner:u}),`${u} ${n}`);for(const id of[undefined,null,0,'',{},['h'],'h','__proto__'])for(const u of['ann','bob'])assert(!L.apply(S,u,{t:'rm',id}));assert.strictEqual(JSON.stringify(S),b,'a refused action changes nothing');
  assert(L.apply(S,'bob',{t:'rm',id:byName(S,'B1')}));assert(L.apply(S,'ann',{t:'rm',id:byName(S,'A1')}));same(S.log,[],'one’s own hero goes without a word');const c=byName(S,'C1');assert(L.apply(S,'ann',{t:'rm',id:c}));assert.strictEqual(names(S),'B2 A2');same(S.log,[{t:'C1 was taken out of the party.',k:c}]);assert(L.apply(S,'cat',{t:'add',cls:'mage',name:'C2'}),'and may come again');
  // What tells cat survives loading and the start of a run, and nothing else does
  S.log.push({t:'old',k:'good'},{t:'older',k:''});S=L.loadState(plain(S));assert(L.apply(S,'bob',{t:'start'}));same(S.log[0],{t:'C1 was taken out of the party.',k:c});assert(!S.log.some(l=>/^old/.test(l.t)));const r=JSON.stringify(S);for(const u of['ann','bob'])assert(!L.apply(S,u,{t:'rm',id:byName(S,'B2')}));assert.strictEqual(JSON.stringify(S),r,'never during a run')});
test('a party that does not say who started it, or names nobody: everyone removes their own heroes only',()=>{for(const by of[undefined,null,'','solo',0,{},['ann'],true]){const x=plain(room());if(by===undefined)delete x.by;else x.by=by;const S=L.loadState(x);assert(S);for(const u of['ann','bob',undefined,null,''])assert(!L.apply(S,u,{t:'rm',id:byName(S,'C1')}),String(by));assert(L.apply(S,'ann',{t:'rm',id:byName(S,'A1')}))}});
test('a removal names the hero’s player: it takes that player’s hero, and none whose player has changed',()=>{let S=room();const b1=byName(S,'B1'),a2=byName(S,'A2');
  assert(L.apply(S,'ann',{t:'rm',id:b1,o:'bob'}));assert.strictEqual(names(S),'A1 C1 B2 A2');const b=JSON.stringify(S);assert(!L.apply(S,'ann',{t:'rm',id:a2,o:'bob'})&&!L.apply(S,'ann',{t:'rm',id:a2,o:'cat'}));assert.strictEqual(JSON.stringify(S),b);
  // odd data: two heroes with one id
  S.heroes.find(h=>h.name==='B2').id=a2;assert(L.apply(S,'ann',{t:'rm',id:a2,o:'bob'}));assert.strictEqual(names(S),'A1 C1 A2');assert(L.apply(S,'ann',{t:'rm',id:a2,o:'ann'}));assert.strictEqual(names(S),'A1 C1')});
test('leaving the party room takes all of one’s own heroes along, and never any during a run',()=>{let S=room();assert(!L.apply(S,'dan',{t:'leave'})&&!L.apply(S,undefined,{t:'leave'}));assert(L.apply(S,'bob',{t:'leave',id:byName(S,'A1'),owner:'ann'}));assert.strictEqual(names(S),'A1 C1 A2');same(S.log,[]);assert(L.apply(S,'ann',{t:'leave'}));assert.strictEqual(names(S),'C1');
  S=room();assert(L.apply(S,'ann',{t:'start'}));for(const phase of['play','won','lost']){S.phase=phase;const b=JSON.stringify(S);assert(!L.apply(S,'bob',{t:'leave'}));assert.strictEqual(JSON.stringify(S),b)}});
test('only a member starts a run or takes the party back to the room, and only once',()=>{let S=room();const b=JSON.stringify(S);for(const u of['dan',undefined,null,'','solo'])assert(!L.apply(S,u,{t:'start'}),String(u));assert.strictEqual(JSON.stringify(S),b,'a refused start changes nothing');assert(L.apply(S,'cat',{t:'start'}));
  for(const phase of['won','lost']){S.phase=phase;const r=JSON.stringify(S);for(const u of['dan',undefined,'solo'])assert(!L.apply(S,u,{t:'lobby'}),String(u));assert.strictEqual(JSON.stringify(S),r)}
  // ann goes back and takes cat's hero out. bob's press of the same button arrives a moment later and changes nothing
  assert(L.apply(S,'ann',{t:'lobby'}));const c=byName(S,'C1');assert(L.apply(S,'ann',{t:'rm',id:c}));const r=JSON.stringify(S);assert(!L.apply(S,'bob',{t:'lobby'})&&!L.apply(S,'ann',{t:'lobby'}));assert.strictEqual(JSON.stringify(S),r);same(S.log,[{t:'C1 was taken out of the party.',k:c}]);
  // A solo game: its one player goes back too, also only once
  const T=L.newState('solo','solo');T.solo=true;assert(L.apply(T,'solo',{t:'add',cls:'mage'})&&L.apply(T,'solo',{t:'start'}));T.phase='lost';assert(L.apply(T,'solo',{t:'lobby'}));T.log.push({t:'x',k:''});assert(!L.apply(T,'solo',{t:'lobby'}));assert.strictEqual(T.log.length,1)});
// Start is sent from the party room without k, so a second press that lands once the run has begun finds only the phase in its way
test('a second press of Start that arrives once the run has begun changes nothing',()=>{const S=room();assert(L.apply(S,'ann',{t:'start'}));
  for(const phase of['play','won','lost']){S.phase=phase;const b=JSON.stringify(S);for(const u of['ann','bob'])assert(!L.apply(S,u,{t:'start'}),phase+' '+u);assert.strictEqual(JSON.stringify(S),b,phase)}});
// Elite foes
const boom={el:'explosive',hp:1,mhp:60,dmg:4},bursts=S=>S.log.filter(l=>/ bursts\.$/.test(l.t)).length;// a blast of 6
test('each kind of elite does what its card says',()=>{
  let S=fight(hall,[['knight',3,8]],[['goblin',12,8,{el:'fast'}]]);act(S,{t:'end'});same(at(S.foes[0]),[6,8],'6 steps, not 4');
  const P=L.newState('t','p0');L.apply(P,'p0',{t:'add',cls:'knight'});P.phase='play';const arms=new Set();for(let s=1;s<900;s++){P.seed=s*31;P.floor=2;L.populate(P);P.foes.forEach(f=>{if(f.el)assert.strictEqual(f.mhp,Math.round(L.FO[f.kind].hp*1.3*1.75));assert.strictEqual(f.arm,(L.FO[f.kind].arm||0)+(f.el==='armored'?2:0));if(f.el==='armored')arms.add(f.kind)})}assert(arms.size>2);
  S=fight(hall,[['knight',3,8]],[['goblin',4,8,{el:'vampiric',hp:20,dmg:9}]]);act(S,{t:'end'});assert.strictEqual(S.foes[0].hp,27,'9 less 2 armor');S.foes[0].hp=58;act(S,{t:'end'});assert.strictEqual(S.foes[0].hp,60);
  S=fight(yard,[['knight',5,6],['mage',5,7],['rogue',9,9]],[['goblin',6,6,boom],['goblin',7,6],['brute',12,9]]);assert(L.hd(5,7,6,6)===1);S.heroes[0].arm=1;assert(skill(S,'h0','strike',6,6));
  same(S.heroes.map(h=>h.mhp-h.hp),[5,6,0],'armor helps against a blast');same(S.foes.map(f=>f.hp),[54,60]);assert(S.log.some(l=>l.t==='Explosive goblin falls to H0.'));assert.strictEqual(S.bag.length,1,'an elite always drops');assert(S.bag[0].rar>=1);
  S.heroes[0].ap=1;S.heroes[0].cd={};S.foes=S.foes.slice(0,1);Object.assign(S.foes[0],{x:6,y:6,...boom});S.heroes[0].st={guard:1};S.heroes[0].hp=20;const open0=L.heroTakes({arm:S.heroes[0].arm,st:{}},9),shut0=L.heroTakes(S.heroes[0],9);assert.strictEqual(open0-shut0,2,'guard counts');const due=L.heroTakes(S.heroes[0],L.blast(S.foes[0]));skill(S,'h0','strike',6,6);assert.strictEqual(S.foes.length,0);assert(due>0)});
test('a blast that leaves a foe on its last hit point leaves it standing',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6,boom],['goblin',7,6]]),f=S.foes[1];f.hp=L.foeTakes(f,L.blast(S.foes[0]))+1;S.heroes[0].hp=S.heroes[0].mhp=900;
  assert(skill(S,'h0','strike',6,6));assert.strictEqual(bursts(S),1);same(S.foes.map(f=>[f.id,f.hp]),[['f1',1]]);assert(!S.log.some(l=>/caught in the blast/.test(l.t)),S.log.map(l=>l.t).join(' | '))});
test('a vampiric foe drinks only what it can: unhurt, it shows no +0',()=>{const S=fight(hall,[['knight',5,8]],[['goblin',6,8,{el:'vampiric'}]]),h=S.heroes[0],f=S.foes[0];h.hp=h.mhp=900;
  act(S,{t:'end'});assert(h.hp<900,'it hits');assert.strictEqual(f.hp,60);assert(!S.fx.some(x=>x.x===f.x&&x.y===f.y&&x.s[0]==='+'),JSON.stringify(S.fx));
  f.hp=50;act(S,{t:'end'});assert(f.hp>50);assert(S.fx.some(x=>x.x===f.x&&x.y===f.y&&x.s==='+'+(f.hp-50)),JSON.stringify(S.fx))});
test('only elites in sight are announced, and a mend never names a foe out of sight',()=>{const S=fight(hall,[['knight',3,8]],[['goblin',6,8,{awake:false}],['brute',12,8,{awake:false,el:'fast'}]]);S.mode='explore';S.log=[];L.wake(S,new Set([I(6,8)]));assert(S.foes.every(f=>f.awake));assert(!S.log.some(l=>/elite/.test(l.t)));
  const T=fight(hall,[['knight',3,8]],[['goblin',6,8,{awake:false}],['brute',7,8,{awake:false,el:'fast'}]]);T.mode='explore';T.log=[];L.wake(T,new Set([I(6,8),I(7,8)]));assert(T.log.some(l=>/elite/.test(l.t)));
  const U=fight(row(8,2,16),[['knight',2,8]],[['shaman',8,8],['brute',11,8,{hp:20}]]);assert(!L.vis(U).has(I(11,8)));assert(/out of sight/.test(L.intentTxt(U,U.foes[0])),L.intentTxt(U,U.foes[0]))});
test('blasts chain, each foe bursts once, and an area skill never hits the dead',()=>{
  let S=fight(hall,[['ranger',3,8]],[5,6,7,8,9].map(x=>['goblin',x,8,{...boom,hp:x===5?1:6}]).concat([['brute',10,8,{hp:60,arm:1}]]));const dry=S.rc;assert(skill(S,'h0','shot',5,8));assert.strictEqual(bursts(S),5);same(S.foes.map(f=>[f.kind,f.hp]),[['brute',55]]);assert.strictEqual(S.bag.length,5);assert.strictEqual(S.mode,'combat');
  S=fight(yard,[['mage',4,4]],[[6,6],[7,6],[6,5],[7,5],[6,7]].map(([x,y])=>['goblin',x,y,boom]).concat([['brute',12,9]]));S.seen='1'.repeat(W*H);assert(skill(S,'h0','fireball',6,6));assert.strictEqual(bursts(S),5);assert.strictEqual(S.foes.length,1);assert.strictEqual(S.log.filter(l=>/falls to|caught in the blast/.test(l.t)).length,5,'nobody dies twice');assert.strictEqual(S.bag.length,5);
  S=fight(hall,[['ranger',3,8]],[['goblin',5,8,boom],['goblin',6,8,{st:{vuln:2},arm:1}]]);skill(S,'h0','shot',5,8);assert.strictEqual(S.foes[0].hp,60-8,'doom and armor count')});
test('a blast and the end of a fight or a run',()=>{
  let S=fight(hall,[['knight',5,8]],[['goblin',6,8,boom]]);S.heroes[0].hp=3;assert(skill(S,'h0','strike',6,8));assert.strictEqual(S.phase,'lost','the last hero and the last foe go together');
  S=fight(hall,[['knight',5,8],['mage',2,8]],[['goblin',6,8,boom]]);S.heroes[0].hp=3;assert(skill(S,'h0','strike',6,8));assert.strictEqual(S.phase,'play');assert.strictEqual(S.mode,'explore');assert(!S.heroes[0].down&&S.heroes[0].hp>0,'up again when the fight is over');apart(S);
  S=fight(hall,[['knight',5,8]],[['goblin',6,8,boom],['warden',7,8,{hp:2}]]);S.heroes[0].hp=3;assert(skill(S,'h0','strike',6,8));assert.strictEqual(S.phase,'won');assert(!S.heroes[0].down,'the fall of the boss ends it all');
  S=fight(hall,[['knight',5,8]],[['goblin',6,8,boom],['goblin',7,8,{...boom,hp:2}],['warden',8,8,{hp:2}]]);assert(skill(S,'h0','strike',6,8));assert.strictEqual(S.phase,'won','through a chain');
  const sick=()=>({...boom,hp:2,st:{poison:2,pd:3}});
  S=fight(hall,[['knight',5,8]],[['goblin',6,8,sick()],['goblin',12,8]]);S.heroes[0].hp=3;act(S,{t:'end'});assert.strictEqual(S.phase,'lost','poison on the enemy turn');assert(S.foes.every(f=>f.hp>0));
  S=fight(hall,[['knight',3,8]],[['goblin',6,8,sick()],['warden',7,8,{hp:2}],['goblin',8,8]]);act(S,{t:'end'});assert.strictEqual(S.phase,'won');
  S=fight(hall,[['knight',5,8],['mage',2,8]],[['goblin',6,8,sick()],['goblin',7,8,{hp:2}]]);S.heroes[0].hp=3;act(S,{t:'end'});assert.strictEqual(S.mode,'explore','a foe caught in it does not act');assert(S.heroes.every(h=>!h.down))});
test('a caster felled by the blast stays down, and the round goes on without them',()=>{
  let S=fight(hall,[['warlock',5,8],['knight',2,8]],[['goblin',6,8,boom],['goblin',12,8]]);S.heroes[0].hp=2;S.heroes[0].eq.trinket={id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{leech:20}};assert(skill(S,'h0','drain',6,8));assert(S.heroes[0].down&&S.heroes[0].hp===0,'no lifesteal from beyond');assert.strictEqual(S.round,1,'the knight still has a turn');
  S=fight(hall,[['warlock',5,8],['knight',2,8]],[['goblin',6,8,boom],['goblin',12,8]]);S.heroes[1].owner='p1';S.heroes[0].hp=2;assert(L.apply(S,'p1',{t:'end'}));assert(skill(S,'h0','drain',6,8));assert(S.heroes[0].down);assert.strictEqual(S.round,2,'p1 was done and p0 has nobody left')});
test('elites are rolled from the seed: same on every client, about as many as planned, never at the start, one a room',()=>{for(const n of[1,3,6]){const seen=[0,0,0];for(let s=1;s<=400;s++)for(let f=1;f<=3;f++){const mk=()=>{const S=L.newState('t','p');for(let i=0;i<n;i++)L.apply(S,'p',{t:'add',cls:'knight',name:'a'});S.phase='play';S.seed=s*7717;S.floor=f;L.populate(S);return S},A=mk(),B=mk(),bare=S=>S.foes.map(({id,...o})=>o);
      same(bare(A),bare(B));const e=A.foes.filter(x=>x.el);seen[f-1]+=e.length/400;assert(e.every(x=>L.elite(x)&&x.g!==0&&!L.FO[x.kind].boss));assert.strictEqual(new Set(e.map(x=>x.g)).size,e.length)}
    console.log(`    ${n} heroes, elites by floor: ${seen.map(x=>x.toFixed(2)).join(', ')}`);const mean=(seen[0]+seen[1]+seen[2])/3;assert(seen[0]<seen[1]&&seen[1]<seen[2]);assert(n===1?mean>.7&&mean<1.3:n===6?mean>2&&mean<3:mean>1.2&&mean<2)}});
test('old saves without elites and odd values of el load and play on',()=>{for(const el of[undefined,null,'','__proto__','constructor','giant',7,{}]){const S=fight(hall,[['knight',5,8]],[['goblin',6,8,{hp:3}],['goblin',7,8]]);if(el!==undefined)S.foes.forEach(f=>f.el=el);const T=L.loadState(plain(S));assert(T);same(T,plain(S));assert.strictEqual(L.elite(T.foes[0]),null);assert.strictEqual(L.foeName(T.foes[0]),'Goblin');assert.strictEqual(L.foeMv(T.foes[0]),4);assert(L.intentTxt(T,T.foes[0]));assert(skill(T,'h0','strike',6,8)&&act(T,{t:'end'}));assert(T.foes.length===1)}});

// What the page foretells
const KINDS=Object.keys(L.FO),ELS=[undefined,undefined,...Object.keys(L.EL)],CLSS=Object.keys(L.CL);
// Heroes and foes strewn over a real floor, with random health and effects
function melee(R,s){const n=1+Math.floor(R()*6),S=L.newState('t','p0'),pick=a=>a[Math.floor(R()*a.length)];for(let i=0;i<n;i++)L.apply(S,'p0',{t:'add',cls:pick(CLSS),name:'H'+i});assert(L.apply(S,'p0',{t:'start'}));S.seed=S.lseed=S.useed=s;S.floor=1+s%3;S.loot=[];S.traps=[];S.vault=S.haven=-1;S.log=[];S.seen='1'.repeat(W*H);S.mode='combat';S.round=1+Math.floor(R()*30);S.ready={};
  const m=L.mapOf(S),o=pick(m.rooms),near=L.cellsWithin(o.x,o.y,3+Math.floor(R()*5)).filter(([x,y])=>m.t[I(x,y)]),take=()=>near.splice(Math.floor(R()*near.length),1)[0];
  S.heroes.forEach((h,i)=>{[h.x,h.y]=take();Object.assign(h,{id:'h'+i,ap:3,mp:h.mv,hp:1+Math.floor(R()*h.mhp),arm:Math.floor(R()*4),st:R()<.2?{guard:1,taunt:1}:{}});if(i&&R()<.2)fall(h)});
  S.foes=Array.from({length:1+Math.floor(R()*7)},(_,i)=>{const [x,y]=take(),kind=pick(KINDS),el=L.FO[kind].boss?undefined:pick(ELS),st={};for(const k of['stun','root','poison','vuln'])if(R()<.15)st[k]=1+Math.floor(R()*2);if(st.poison)st.pd=2+Math.floor(R()*3);return{id:'f'+i,kind,x,y,hp:1+Math.floor(R()*25),mhp:30,dmg:2+Math.floor(R()*6),arm:Math.floor(R()*4),awake:true,g:1,st,...(el?{el}:{})}});return S}
test('the intent on the card is what the foe then does, when nobody acts in between',()=>{const R=L.rng(4711),n={};for(let s=1;s<=2500;s++){const S=melee(R,s),f=S.foes[Math.floor(R()*S.foes.length)];S.foes.forEach(o=>{if(o!==f)o.st={stun:9}});const b=JSON.stringify(S),o=L.intent(S,f),say=L.intentTxt(S,f),area=new Set(L.threat(S,f).hit);assert.strictEqual(JSON.stringify(S),b,'looking changes nothing');assert(!/undefined|NaN|null/.test(say),say);
    const T=plain(S);T.fx=[];L.enemyPhase(T);const g=T.foes.find(x=>x.id===f.id);n[o.k]=(n[o.k]||0)+1;if(o.k==='poison'){assert(!g);continue}assert(g||T.phase!=='play');
    if(g)same(at(g),[o.x,o.y]);if(T.mode!=='combat')continue;
    S.heroes.forEach((h,i)=>{const x=o.hits.find(x=>x.id===h.id),u=T.heroes[i];assert.strictEqual(u.hp,Math.max(0,h.hp-(x?x.d:0)),say);if(x){assert.strictEqual(x.down,u.down);assert(area.has(I(h.x,h.y)),'hit outside the area drawn');assert(say.includes(`${h.name} for ${x.d}`));n.hit=(n.hit||0)+1}});
    if(o.k==='mend')assert(T.foes.some((x,i)=>x.hp-S.foes.find(y=>y.id===x.id).hp===o.n));if(o.calls)assert.strictEqual(T.foes.length,S.foes.length+o.calls)}
  console.log('    '+Object.entries(n).map(([k,v])=>v+' '+k).join(', '));assert(n.go>1000&&n.hit>500&&n.mend>50&&n.stun>50&&n.poison>20)});
test('the damage on the card is the damage dealt',()=>{const R=L.rng(99);let n=0,crit=0,kill=0,fl=0;for(let s=1;s<=3000;s++){const S=melee(R,s),h=S.heroes[0],ids=L.CL[h.cls].sk.filter(k=>L.SK[k].dmg&&L.SK[k].tg!=='self'),id=ids[Math.floor(R()*ids.length)];h.ap=3;if(R()<.5)h.eq.trinket={id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{crit:20}};S.foes.forEach(f=>{if(f.el==='explosive')delete f.el});
    const f=S.foes.find(f=>L.validTarget(S,h,id,f.x,f.y));if(!f)continue;const p=L.preview(S,h,id,f),say=L.previewTxt(S,h,id,f),T=plain(S);assert(!/undefined|NaN/.test(say));assert(skill(T,h.id,id,f.x,f.y));const fx=T.fx.filter(q=>q.x===f.x&&q.y===f.y),d=-fx.find(q=>/^-\d/.test(q.s)).s,c=fx.some(q=>q.s==='crit'),g=T.foes.find(x=>x.id===f.id&&x.hp>0);n++;
    assert.strictEqual(d,c?p.max:p.d,say);assert.strictEqual(!g,p.kills==='yes'||c&&p.kills==='crit',say);assert(say.includes(d+' '));if(g)assert.strictEqual(g.hp,f.hp-d);if(c){crit++;assert(p.crit===20)}if(!g)kill++;if(p.flank)fl++}
  console.log(`    ${n} hits, ${crit} crits, ${kill} kills, ${fl} flanked`);assert(n>800&&crit>50&&kill>100&&fl>20)});
test('cards in words: asleep, effects, blast warning',()=>{const S=fight(hall,[['knight',5,8]],[['brute',6,8,{...boom,st:{stun:1,root:2,poison:3,pd:4,vuln:1}}],['goblin',12,8,{awake:false,g:2}]]);assert.strictEqual(L.intentTxt(S,S.foes[1]),'Asleep. It has not noticed you.');same(L.threat(S,S.foes[1]),{go:[],hit:[]});
  same(L.effects(S.foes[0]),['Stunned: loses its next turn.','Rooted: can’t move for 2 turns.','Poisoned: 4 damage a turn, 3 turns left.','Doomed: takes 50% more damage from hits, 1 turn left.']);assert.strictEqual(L.effects({st:{guard:1,taunt:1}}).length,2);
  assert.strictEqual(L.previewTxt(S,S.heroes[0],'strike',S.foes[0]),'Strike: 11 damage (doom +50%). That kills it. Its burst would hit H0 for 4.')});
test('a card handed the foretold round says and draws what it would work out itself',()=>{
  const S=fight(hall,[['knight',3,8]],[['goblin',6,8],['goblin',12,8,{awake:false,g:2}],['goblin',8,8,{st:{stun:1}}],['goblin',9,8,{st:{root:2}}]]);
  for(const f of S.foes){const o=L.intent(S,f);same(L.threat(S,f,o),L.threat(S,f));assert.strictEqual(L.intentTxt(S,f,o),L.intentTxt(S,f))}
  // and what it is handed is what counts: no round is played again
  const f=S.foes[0];assert.strictEqual(L.intentTxt(S,f,{k:'stun',calls:0,hits:[],x:f.x,y:f.y}),'Stunned, so it loses its coming turn.');assert(L.threat(S,f,{k:'move',calls:0,hits:[],x:5,y:2}).go.includes(I(5,2)))});
// Several foes awake: each card has to count on those who move first
test('a card counts on the foes that act before it',()=>{
  let S=fight(hall,[['knight',3,8]],[['goblin',7,8],['goblin',8,8]]),o=L.intent(S,S.foes[1]);same([o.x,o.y],[5,8],'the one in front moves on');assert(L.intentTxt(S,S.foes[1]).startsWith('Likely to move towards H0'));assert(L.threat(S,S.foes[1]).hit.includes(I(3,8)));assert(L.threat(S,S.foes[0]).go.every(k=>k%W<8),'the one behind is still there');
  S=fight(hall,[['ranger',3,8],['knight',2,8]],[['goblin',4,8,{dmg:99}],['archer',6,8]]);o=L.intent(S,S.foes[1]);same(o.hits.map(x=>x.id),['h1'],'the ranger is down by then');
  for(const st of[{root:1},{stun:1}]){S=fight(hall,[['knight',3,8]],[['goblin',7,8,{st}],['goblin',8,8]]);assert(L.threat(S,S.foes[1]).go.every(k=>k%W>7),'held fast, it stands in the way');assert.strictEqual(L.intentTxt(S,S.foes[1]),'Likely to wait: it can’t get any closer to H0.')}
  S=fight(hall,[['knight',3,8]],[['goblin',7,8,{st:{root:1,poison:1,pd:2},hp:2}],['goblin',8,8]]);same(L.intent(S,S.foes[1]).x,4);assert(L.threat(S,S.foes[1]).hit.includes(I(3,8)),'dead before that')});
test('the card of a foe that never gets its turn',()=>{
  // Caught in the burst of a foe that dies of poison first: the card says so, its area is drawn as before, and the enemy turn agrees
  for(const el of['','explosive']){const S=fight(hall,[['knight',3,8]],[['goblin',8,8,{...boom,hp:2,st:{poison:1,pd:2}}],['goblin',9,8,{hp:1,...el&&{el}}]]),f=S.foes[1],b=JSON.stringify(S);same(L.intent(S,f),{k:'blast',calls:0,hits:[],x:9,y:8});
    assert.strictEqual(L.intentTxt(S,f),`Likely to be caught in a blast before it acts${el&&', and to burst'}.`);assert(L.threat(S,f).go.includes(I(9,8)));assert.strictEqual(JSON.stringify(S),b,'looking changes nothing');
    assert(act(S,{t:'end'}));assert(!S.foes.includes(f));assert(S.log.some(l=>/^(Explosive g|G)oblin is caught in the blast\.$/.test(l.t)))}
  let S=fight(hall,[['knight',5,8]],[['goblin',6,8,{dmg:99}],['goblin',4,8]]);same(L.intent(S,S.foes[0]).hits[0].down,true);assert.strictEqual(L.intent(S,S.foes[1]).k,'none','the run is over by then')});
test('a rune under a hero on 1 HP between fights is spent without a word of 0 damage',()=>{const S=fight(hall,[['mage',3,8]],[]),h=S.heroes[0],last=()=>S.log[S.log.length-1].t;S.mode='explore';S.traps=[I(4,8)];h.hp=1;
  assert(act(S,{t:'move',h:'h0',x:4,y:8}));same([h.hp,h.down,S.traps],[1,false,[]]);assert.strictEqual(last(),'H0 steps on a rune, but it can’t hurt them any further.');assert(!S.log.some(l=>/ 0 damage/.test(l.t)));
  h.hp=3;S.traps=[I(5,8)];assert(act(S,{t:'move',h:'h0',x:5,y:8}));assert.strictEqual(h.hp,1);assert.strictEqual(last(),'H0 steps on a rune and takes 2 damage.')});
test('a vault is announced while it holds a chest, also when its guards wake again',()=>{const S=L.newState('t','p0');L.apply(S,'p0',{t:'add',cls:'knight'});assert(act(S,{t:'start'}));let s=0;do{S.seed=S.lseed=S.useed=++s;L.populate(S)}while(S.vault<0);
  const rm=L.mapOf(S).rooms[S.vault],chests=S.loot.filter(l=>l.k==='chest'&&L.hd(l.x,l.y,rm.x,rm.y)<=rm.r),guards=S.foes.filter(f=>f.g===S.vault);assert.strictEqual(chests.length,2);assert(guards.length);
  const rouse=()=>{guards.forEach(f=>f.awake=false);S.mode='explore';S.log=[];assert(L.wake(S,new Set(guards.map(f=>I(f.x,f.y)))));return S.log.filter(l=>/treasure vault/.test(l.t)).map(l=>l.t)},two=['A treasure vault. Two chests, and guards to match.'];
  same(rouse(),two);same(rouse(),two,'the chests are still there');chests[0].used=true;same(rouse(),['A treasure vault. One chest is left, and guards to match.']);chests[1].used=true;same(rouse(),[],'an emptied vault is no news')});
// The bot plays whole runs. At every end of a round each card is held against what the log and the map then say
const VERB=/^(.+) (hits|shoots|cleaves|throws embers at|puffs spores at) (.+)\.$/;
test('through whole runs every card tells what the foe does at the end of the turn',()=>{const n={cards:0,crowd:0,hits:0,mends:0,dead:0};
  const round=S=>{const b=JSON.stringify(S),V=L.vis(S),say=[],due=[],left=S.heroes.map(h=>h.hp-(h.st.poison?h.st.pd:0)-(h.st.burn?h.st.bd:0)),os=S.foes.map(f=>L.intent(S,f)),up=S.foes.filter(f=>f.awake).length;
    S.foes.forEach((f,i)=>{const o=os[i],t=L.intentTxt(S,f),zone=L.threat(S,f).hit;assert(!/undefined|NaN|null|blocked/.test(t),t);if(V.has(I(f.x,f.y))&&f.awake){n.cards++;if(up>1)n.crowd++}
      if(o.k==='poison')due.push(L.foeName(f)+' dies');if(o.k==='mend'){due.push(L.foeName(f)+' mends');n.mends++}if(o.hits.length)due.push(L.foeName(f)+': '+o.hits.map(x=>x.n).join(', '));
      for(const x of o.hits){const k=S.heroes.findIndex(h=>h.id===x.id),h=S.heroes[k];n.hits++;left[k]-=x.d;assert(t.includes(`${x.n} for ${x.d}`),t);assert(zone.includes(I(h.x,h.y)),'hit outside the area drawn')}});
    assert.strictEqual(JSON.stringify(S),b,'looking changes nothing');
    const T=plain(S);T.log=[];T.log.splice=()=>[];assert(L.apply(T,'p',{t:'end'}));for(const l of T.log){const a=VERB.exec(l.t),m=/^(.+) mends /.exec(l.t),d=/^(.+) succumbs to poison/.exec(l.t);if(a)say.push(a[1]+': '+a[3]);else if(m)say.push(m[1]+' mends');else if(d)say.push(d[1]+' dies')}
    const at=`seed ${S.seed}, floor ${S.floor}, round ${S.round}`;same(say,due,at);if(T.phase!=='play')return;
    S.foes.forEach((f,i)=>{const g=T.foes.find(x=>x.id===f.id);if(os[i].k==='blast')assert(!g,'a foe whose card says blast is gone after the round, '+at);if(g)same([g.x,g.y],[os[i].x,os[i].y],at);else n.dead++;if(g&&T.mode==='combat'&&f.awake)assert.strictEqual(g.awake,os[i].k!=='rest',at)});
    if(T.mode==='combat'&&!T.log.some(l=>/ bursts\.$/.test(l.t)))T.heroes.forEach((h,k)=>{if(!S.heroes[k].down)assert.strictEqual(h.hp,Math.max(0,left[k]),at)})};
  const M=[Math.random,L.Math.random],C=Object.keys(L.CL),B=require('./bot.js')({...L,apply:(S,u,a)=>{if(a.t==='end'&&S.mode==='combat'){const r=[Math.random,L.Math.random];L.Math.random=L.rng(1);round(S);[Math.random,L.Math.random]=r}return L.apply(S,u,a)}});
  for(let s=0;s<+(process.env.RUNS||12);s++){B.seedAll(s*3+11);const S=L.newState('t','p');for(let i=0;i<=s%6;i++)L.apply(S,'p',{t:'add',cls:C[(s+i)%6],name:'H'+i});L.apply(S,'p',{t:'start'});B.play(S,['p'])}[Math.random,L.Math.random]=M;
  console.log('    '+Object.entries(n).map(([k,v])=>v+' '+k).join(', '));assert(n.cards>800&&n.crowd>600&&n.hits>400&&n.mends>50&&n.dead>5)});
// What a fall, a shrine and a blast leave behind
test('a hero who falls holding the line gets up without guard or taunt',()=>{const S=fight(yard,[['knight',6,6],['cleric',5,6]],[['goblin',7,6,{dmg:9}]]),h=S.heroes[0];h.hp=2;assert(skill(S,'h0','hold',6,6));same(h.st,{guard:1,taunt:1});act(S,{t:'end'});assert(h.down);same(h.st,{});assert(skill(S,'h1','revive',6,6));assert(!h.down);same(L.effects(h),[]);assert.strictEqual(L.heroTakes(h,9),7,'the plain 2 armor')});
test('the log tells the blow before the fall',()=>{const falls=S=>{const t=S.log.map(l=>l.t),i=t.findIndex(x=>/ falls!$/.test(x));return t[i-1]};
  for(const [k,x,want] of[['goblin',6,'Goblin hits H0.'],['archer',8,'Skeleton archer shoots H0.'],['imp',8,'Ember imp throws embers at H0.']]){const S=fight(hall,[['mage',5,8],['knight',3,8]],[[k,x,8,{dmg:9}]]);S.heroes[0].hp=2;act(S,{t:'end'});assert.strictEqual(falls(S),want);same(S.heroes[0].st,{})}
  let S=fight(yard,[['mage',6,6],['rogue',6,5],['knight',12,9]],[['warden',7,6,{dmg:99}]]);assert(L.hd(6,5,7,6)===1);act(S,{t:'end'});same(S.log.map(l=>l.t).slice(-4,-1),['The Bone Warden cleaves H0, H1.','H0 falls!','H1 falls!']);
  S=fight(yard,[['mage',4,4],['knight',6,7]],[['goblin',6,6,boom],['goblin',12,9]]);S.heroes[1].hp=1;assert(L.hd(6,7,6,6)===1);assert(skill(S,'h0','fireball',6,6));const t=S.log.map(l=>l.t),at=x=>t.findIndex(l=>l.startsWith(x));assert(at('H0 uses Fireball')>=0&&at('H0 uses Fireball')<at('Explosive goblin falls to H0')&&at('Explosive goblin falls to H0')<at('Explosive goblin bursts')&&at('Explosive goblin bursts')<at('H1 falls!'),t.join(' | '))});
test('a shrine says what it does',()=>{for(const down of[false,true]){const S=fight(yard,[['knight',6,6],['cleric',5,6],['mage',4,6]],[['goblin',12,9]]);S.loot=[{k:'shrine',x:7,y:6}];S.heroes[0].hp=S.heroes[1].hp=2;if(down)fall(S.heroes[2]);assert(act(S,{t:'move',h:'h0',x:7,y:6}));
  same(S.heroes.map(h=>h.hp),[2+19,2+15,down?Math.ceil(22*.3):22]);assert.strictEqual(S.log.filter(l=>/shrine/.test(l.t)).pop().t,`H0 touches the shrine. It heals the party for half of max HP${down?' and lifts the fallen to 30%':''}.`)}});
test('a shrine names only those it gets up: a body with no free floor left stays down and is not said to be lifted',()=>{
  const S=fight(row(8,5,7),[['knight',5,8],['rogue',6,8],['mage',6,8]],[['goblin',7,8]]),[k,r,g]=S.heroes;S.loot=[{k:'shrine',x:6,y:8}];fall(r);fall(g);assert(act(S,{t:'move',h:'h0',x:6,y:8}));
  assert(!r.down&&g.down,'one free hex, so one gets up');same(at(r),[5,8]);apart(S);const t=S.log.filter(l=>/shrine/.test(l.t));assert.strictEqual(t.length,1);assert.strictEqual(t[0].t,'H0 touches the shrine. It heals the party for half of max HP and lifts H1 to 30%.')});
// A fight that ends and the next one on the same floor both start at round 1, so End turn and a called round also say which fight they are for
test('the fight counter: a default for states from before it, decided by the field and not by v',()=>{const S=L.newState('t','p0');assert.strictEqual(S.fc,0);const o=plain(S);delete o.fc;
  for(const v of[1,2,3,4])assert.strictEqual(L.loadState({...o,v}).fc,0,'v '+v);for(const x of[null,-1,1.5,'3',NaN,1e300,{},[2]])assert.strictEqual(L.loadState({...S,fc:x}).fc,0,String(x));
  assert.strictEqual(L.loadState({...S,v:2,fc:7}).fc,7,'an older page keeps what it does not know');same(L.migrate(L.migrate(o)),L.migrate(o))});
test('an End turn or a called round from an earlier fight is refused at round 1 of the next; one without a fight number, from an older page, is taken as before',()=>{const IDLE=120000;
  const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9,{awake:false,g:2}]]);S.heroes[1].owner='p1';S.mode='explore';S.round=0;const fc=S.fc;assert(Number.isInteger(fc));
  assert(L.wake(S,new Set([I(12,9)])));assert.strictEqual(S.mode,'combat');assert.strictEqual(S.round,1);assert.strictEqual(S.fc,fc+1,'each fight is counted as it starts');const b=JSON.stringify(S);
  for(const a of[{t:'end',r:1,fc},{t:'end',fc},{t:'end',r:1,fc:String(fc+1)},{t:'force',r:1,fc,rev:S.rev}])assert(!act(S,a),JSON.stringify(a));assert.strictEqual(JSON.stringify(S),b,'refused, and nothing changed');
  assert(act(S,{t:'end',r:1,fc:fc+1}));same(S.ready,{p0:true});const T=JSON.parse(b);assert(L.apply(T,'p0',{t:'end',r:1}));same(T.ready,{p0:true});
  const F=JSON.parse(b);F.at=1e12;assert(L.apply(F,'p0',{t:'end'}));const f=JSON.stringify(F);assert(!L.apply(F,'p0',{t:'force',r:1,fc,now:F.at+IDLE}));assert.strictEqual(JSON.stringify(F),f);
  assert(L.apply(F,'p0',{t:'force',r:1,fc:fc+1,now:F.at+IDLE}));assert.strictEqual(F.round,2)});
test('a blast that reaches a sleeper wakes its group, who wait for the next round',()=>{const bend=[...row(8,3,9),[9,9],[9,10],[8,10]],mk=(o,first)=>{const z=[['brute',9,9,{awake:false,g:2}],['goblin',8,10,{awake:false,g:2}]],x=['goblin',9,8,{...boom,...o}];return fight(bend,[['ranger',3,8],['knight',4,8]],first?[...z,x]:[x,...z])};
  let S=mk({});assert(!L.vis(S).has(I(9,9))&&L.hd(9,8,9,9)===1);assert(skill(S,'h0','shot',9,8));same(S.foes.map(f=>[f.hp,f.awake]),[[54,true],[60,true]]);assert.strictEqual(S.mode,'combat','the fight goes on');
  for(const first of[true,false]){S=mk({hp:2,st:{poison:2,pd:3}},first);act(S,{t:'end'});same(S.foes.map(f=>[f.hp,f.awake,f.x,f.y]),[[54,true,9,9],[60,true,8,10]],'by poison on the enemy turn: awake, but not yet moving');assert.strictEqual(S.mode,'combat');act(S,{t:'end'});assert(S.foes.some(f=>f.x!==9||f.y!==9))}});
test('the run is won the moment the Bone Warden falls: an area skill hits nothing more, and nobody bursts after it',()=>{
  const tail=S=>{const t=S.log.map(l=>l.t);return t.slice(t.indexOf('The Bone Warden crumbles. The Depths are yours.')+1)};
  let S=fight(yard,[['mage',7,6],['knight',7,8]],[['goblin',9,6,{hp:1,mhp:10}],['warden',10,6,{hp:1,mhp:70}],['goblin',10,7,{hp:1,mhp:10,...boom}]]);S.heroes[0].up=['leech'];const bag=S.bag.length;
  assert(skill(S,'h0','fireball',10,6));assert.strictEqual(S.phase,'won');same(tail(S),[],'nothing happens after the win');assert.strictEqual(S.foes.find(f=>f.id==='f2').hp,1,'the goblin after the Warden is not hit');assert(S.bag.length<=bag+1);
  // An explosive Warden: its fall is the end, no burst
  S=fight(yard,[['mage',7,6],['knight',7,8]],[['warden',10,6,{hp:1,mhp:70,el:'explosive',dmg:4}],['goblin',11,6]]);assert(skill(S,'h0','fireball',10,6));assert.strictEqual(S.phase,'won');same(tail(S),[]);assert.strictEqual(S.foes.find(f=>f.id==='f1').hp,60,'the goblin after it is not hit');
  // A goblin's burst that brings the Warden down: the blast goes no further
  S=fight(yard,[['ranger',5,6],['knight',5,8]],[['goblin',9,6,{...boom}],['warden',10,6,{hp:1,mhp:70,el:'explosive',dmg:4}],['goblin',9,7,{...boom}]]);assert(skill(S,'h0','shot',9,6));assert.strictEqual(S.phase,'won');same(tail(S),[]);assert.strictEqual(S.foes.find(f=>f.id==='f2').hp,1,'the second goblin is not caught')});
// What an area skill reaches, and what its card says, against the real cast
const loss=(S,id,[x,y])=>{const T=plain(S);assert(skill(T,'h0',id,x,y),id);return S.foes.map(f=>{const g=T.foes.find(o=>o.id===f.id);return g?f.hp-g.hp:f.hp})};
test('an area skill reaches a foe from a hex beside it: the card aims there and says what the cast does',()=>{
  let S=fight(row(8,2,14),[['mage',2,8]],[['goblin',8,8,{hp:20}]]),h=S.heroes[0],f=S.foes[0];const ring=plain(L.cellsWithin(8,8,1,true));
  assert(!L.validTarget(S,h,'fireball',8,8));same(L.aimAt(S,h,'fireball',f),[7,8]);same(L.cellsWithin(8,8,1,true),ring,'cached lists stay as they were');
  const p=L.preview(S,h,'fireball',f,[7,8]);assert.strictEqual(loss(S,'fireball',[7,8])[0],p.d);assert(L.previewTxt(S,h,'fireball',f,[7,8]).startsWith(`Fireball: ${p.d} damage. Leaves it at ${20-p.d} HP.`));
  assert.strictEqual(L.aimAt(S,h,'bolt',f),null,'a single target has no way round');f.x=9;assert.strictEqual(L.aimAt(S,h,'fireball',f),null,'out of reach of every area');
  S=fight(row(8,2,14),[['warlock',2,8]],[['goblin',8,8,{hp:20}]]);same(L.aimAt(S,S.heroes[0],'swarm',S.foes[0]),[7,8]);assert.strictEqual(loss(S,'swarm',[7,8])[0],L.preview(S,S.heroes[0],'swarm',S.foes[0],[7,8]).d);
  S=fight(row(8,2,14),[['mage',5,8]],[['goblin',7,8,{hp:20}]]);h=S.heroes[0];h.up=['nova'];same(L.aimAt(S,h,'nova',S.foes[0]),[5,8],'a skill on the caster aims at the caster');h.up=[];
  S=fight(row(8,2,14),[['mage',2,8]],[['goblin',6,8]]);same(L.aimAt(S,S.heroes[0],'fireball',S.foes[0]),[6,8],'its own hex first')});
test('an area skill that fells an explosive foe: its burst on the foe beside it is on the card',()=>{
  const mk=(hp,swap,o)=>{const fs=[['goblin',7,8,{el:'explosive',hp:1,dmg:6,...o}],['brute',8,8,{hp,mhp:60}]];return fight(row(8,2,14),[['mage',3,8]],swap?fs.reverse():fs)};
  for(const swap of[false,true])for(const [hp,at] of[[18,[7,8]],[25,[7,8]],[25,[8,8]],[9,[7,8]]]){const S=mk(hp,swap),h=S.heroes[0],b=S.foes.find(f=>f.kind==='brute'),p=L.preview(S,h,'fireball',b,at),say=L.previewTxt(S,h,'fireball',b,at),real=loss(S,'fireball',at)[S.foes.indexOf(b)];
    assert.strictEqual(Math.min(p.d,hp),real,say);assert.strictEqual(p.kills==='yes',real>=hp,say);assert.strictEqual(p.b,hp>9?9:0,'nothing more for a foe the cast kills by itself');assert.strictEqual(/with a burst/.test(say),hp>9,say);if(hp===18)assert(say.endsWith('That kills it.'),say);if(hp===25)assert(say.includes('Leaves it at 7 HP'),say)}
  let S=mk(25,false,{hp:20});assert.strictEqual(L.preview(S,S.heroes[0],'fireball',S.foes[1]).b,0,'an explosive foe the cast leaves standing does not burst');assert.strictEqual(loss(S,'fireball',[8,8])[1],9);
  S=fight(row(8,2,14),[['mage',3,8]],[['goblin',6,8,{el:'explosive',hp:1,dmg:6}],['brute',8,8,{hp:25}]]);assert.strictEqual(L.preview(S,S.heroes[0],'fireball',S.foes[1],[7,8]).b,0,'not beside it: no burst reaches it');
  S=mk(25,false);S.heroes[0].eq.trinket={id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{crit:20}};assert(L.previewTxt(S,S.heroes[0],'fireball',S.foes[1]).startsWith('Fireball: 18 damage (with a burst), or 27 with a crit (20% chance). A crit would kill it. Leaves it at 7 HP.'))});
test('a certain crit: the card counts it, kills when it kills, and shows at most 100%',()=>{
  const it=(id,slot,st)=>({id,slot,base:'x',rar:3,ilvl:3,n:'x'+id,af:[],st});
  for(const ups of[['crit','crit'],['crit','crit','crit']]){const S=fight(row(8,2,12),[['rogue',4,8]],[['goblin',5,8,{hp:12}]]),h=S.heroes[0];h.up=ups;L.wear(h,'weapon',{...it('a','weapon',{crit:30}),w:'dagger'});L.wear(h,'trinket',it('b','trinket',{crit:20}));
    const p=L.preview(S,h,'stab',S.foes[0]),say=L.previewTxt(S,h,'stab',S.foes[0]);assert(p.sure&&p.crit===100&&p.kills==='yes'&&p.d===p.max,say);assert.strictEqual(say,`Backstab: ${p.d} damage (flank +3, crit 100%). That kills it.`);
    for(let i=0;i<50;i++){const T=plain(S);T.rc=i;assert(skill(T,'h0','stab',5,8));assert(!T.foes.length&&T.fx.some(q=>q.s==='-'+p.d))}
    S.foes[0].hp=60;assert(L.previewTxt(S,h,'stab',S.foes[0]).endsWith(`Leaves it at ${60-p.d} HP.`));assert.strictEqual(loss(S,'stab',[5,8])[0],p.d)}});
test('what a rune would do between fights is what it does: never past 1 HP',()=>{
  for(const [mode,hp] of[['explore',3],['explore',1],['explore',30],['combat',3],['combat',30]]){const S=fight(row(8,2,12),[['mage',3,8]],mode==='combat'?[['goblin',12,8]]:[]);S.mode=mode;S.traps=[I(4,8)];const h=S.heroes[0];h.hp=hp;
    const n=L.runeHit(S,h);assert(act(S,{t:'move',h:'h0',x:4,y:8}));assert.strictEqual(hp-h.hp,Math.min(hp,n),`${mode}, ${hp} HP`);assert.strictEqual(n,mode==='combat'?L.heroTakes(h,L.runeDmg(S)):Math.min(hp-1,L.heroTakes(h,L.runeDmg(S))));
    if(!n)assert(/can’t hurt them any further/.test(S.log[S.log.length-1].t))}});
test('the way down is from the stairs only: a hero off them, or on a floor with none, is refused',()=>{
  for(const loot of[[{k:'stairs',x:9,y:8}],[],[{k:'chest',x:5,y:6,used:true}]]){const S=fight(yard,[['knight',5,6],['mage',9,8]]);S.mode='explore';S.foes=[];S.loot=loot;const was=JSON.stringify(S);
    assert(!act(S,{t:'descend',h:'h0'}),JSON.stringify(loot));assert.strictEqual(JSON.stringify(S),was)}
  const S=fight(yard,[['knight',5,6],['mage',9,8]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:9,y:8}];assert(act(S,{t:'descend',h:'h1'}),'the one on them goes');assert.strictEqual(S.floor,2)});
test('no way down from the last floor, and levels stop at 99, whatever a save holds',()=>{
  let S=fight(yard,[['knight',7,6]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:7,y:6}];S.floor=L.FLOORS;const was=JSON.stringify(S);assert(!act(S,{t:'descend',h:'h0'}));assert.strictEqual(JSON.stringify(S),was);
  S=fight(yard,[['knight',7,6],['mage',8,6]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:7,y:6}];S.heroes[0].lvl=99;S.heroes[1].lvl=98;assert(act(S,{t:'descend',h:'h0'}));same(S.heroes.map(h=>h.lvl),[99,99]);assert(L.loadState(plain(S)))});
test('the map cache keeps the last few maps, and a map made again is the same map',()=>{const dump=m=>JSON.stringify([[...m.t],m.rooms,m.end]),a=L.getMap(7101,1),was=dump(a);
  for(let s=1;s<=7;s++)L.getMap(7101+s,2);assert.strictEqual(L.getMap(7101,1),a,'still kept, and used again');for(let s=1;s<=7;s++)L.getMap(7201+s,2);assert.strictEqual(L.getMap(7101,1),a,'touched, so the others went first');
  for(let s=1;s<=8;s++)L.getMap(7301+s,3);const b=L.getMap(7101,1);assert.notStrictEqual(b,a,'dropped after 8 others');assert.strictEqual(dump(b),was);assert(!b.lc&&!b.vc,'sight is worked out again')});
test('a second, shorter Doom mark or stun never cuts a longer one short: the longer clock wins, as with every other effect',()=>{
  const S=fight(yard,[['warlock',5,6],['warlock',5,8],['knight',7,7]],[['goblin',8,7,{hp:90,mhp:90}]]),[a,b]=S.heroes,f=S.foes[0];a.lvl=2;a.up=['doom'];assert.strictEqual(L.skOf(a,'doom').vuln,3);assert.strictEqual(L.skOf(b,'doom').vuln,2);
  assert(skill(S,'h0','doom',8,7));assert.strictEqual(f.st.vuln,3);assert(skill(S,'h1','doom',8,7));assert.strictEqual(f.st.vuln,3,'the shorter mark keeps the longer clock');
  const T=fight(yard,[['warlock',5,6]],[['goblin',8,7,{hp:90,mhp:90,st:{vuln:1}}]]);assert(skill(T,'h0','doom',8,7));assert.strictEqual(T.foes[0].st.vuln,2,'a longer mark still lengthens a shorter one');
  f.st.stun=2;assert(skill(S,'h2','bash',8,7));assert.strictEqual(f.st.stun,2,'a stun of 1 leaves a stun of 2 as it was');delete f.st.stun;S.heroes[2].cd={};S.heroes[2].ap=2;assert(skill(S,'h2','bash',8,7));assert.strictEqual(f.st.stun,1)});
test('a stun, a root or poison still lands on a foe the blow leaves on its last hit point',()=>{for(const[c,s,k]of[['knight','bash','stun'],['ranger','pin','root'],['rogue','venom','poison']]){
  const go=hp=>{const S=fight(yard,[[c,5,6]],[['goblin',6,6,{hp,mhp:60}]]);assert(skill(S,'h0',s,6,6));return S.foes[0]},f=go(60-go(60).hp+1);assert.strictEqual(f.hp,1,s);assert(f.st[k]>0,s+' '+JSON.stringify(f.st))}});
test('a foe that rests keeps what ails it, and its clocks run on while the fight goes on: poison hurts and may kill it, stun, root and Doom wear off. Between fights nothing runs',()=>{const far=row(8,2,24);
  let S=fight(far,[['knight',3,8]],[['goblin',5,8,{hp:900,mhp:900}],['goblin',22,8,{g:2,st:{poison:3,pd:4,stun:2,root:2,vuln:3}}]]);S.heroes[0].hp=S.heroes[0].mhp=900;const f=S.foes[1];
  assert.strictEqual(L.intent(S,f).k,'rest');assert(act(S,{t:'end'}));assert(!f.awake&&S.mode==='combat','its group rests, the other fights on');assert.strictEqual(f.hp,56,'poison hurts on the turn it settles down');same(f.st,{poison:2,pd:4,stun:1,root:1,vuln:2});
  assert(act(S,{t:'end'}));assert(!f.awake);assert.strictEqual(f.hp,52,'and each round after');same(f.st,{poison:1,pd:4,stun:0,root:0,vuln:1});
  S=fight(far,[['knight',3,8]],[['goblin',5,8,{hp:900,mhp:900}],['goblin',22,8,{g:2,hp:3,st:{poison:2,pd:4}}]]);S.heroes[0].hp=S.heroes[0].mhp=900;assert.strictEqual(L.intent(S,S.foes[1]).k,'poison');assert(act(S,{t:'end'}));
  assert(!S.foes.some(x=>x.id==='f1'),'it dies of poison while it rests');assert(S.log.some(l=>/succumbs to poison/.test(l.m||l.t||l)),'and the log says so');
  S=fight(far,[['knight',3,8]],[['goblin',5,8,{hp:900,mhp:900}],['goblin',22,8,{g:2,awake:false,st:{poison:3,pd:4}}]]);S.heroes[0].hp=S.heroes[0].mhp=900;assert(act(S,{t:'end'}));assert.strictEqual(S.foes[1].hp,56,'a foe already asleep when the round starts suffers too');
  S=fight(far,[['knight',3,8]],[['goblin',22,8,{st:{poison:3,pd:4,vuln:3}}]]);assert(act(S,{t:'end'}));assert.strictEqual(S.mode,'explore');const g=S.foes[0],was=plain(g);same(g.st,{poison:2,pd:4,vuln:2},'kept when the fight ends');
  assert(act(S,{t:'move',h:'h0',x:4,y:8}));same(plain(g),was,'between fights nothing runs')});
test('a resting foe whose poison takes its very last hit point dies of it, and its card and the log say so',()=>{for(const awake of[true,false]){
  const S=fight(lane,[['knight',3,8]],[['goblin',5,8,{hp:900,mhp:900}],['goblin',22,8,{g:2,awake,hp:4,st:{poison:2,pd:4}}]]);S.heroes[0].hp=S.heroes[0].mhp=900;assert.strictEqual(L.intent(S,S.foes[1]).k,'poison',String(awake));assert(act(S,{t:'end'}));
  assert(!S.foes.some(x=>x.id==='f1'),String(awake));assert(S.log.some(l=>l.t==='Goblin succumbs to poison.'),S.log.map(l=>l.t).join(' | '))}});
test('a foe asleep at the start of the round that dies of poison bursts before the next foe acts, and that foe\'s card says so',()=>{
  const S=fight(hall,[['knight',3,8]],[['goblin',5,8,{g:2,awake:false,hp:1,dmg:4,el:'explosive',st:{poison:2,pd:3}}],['goblin',6,8,{hp:5}]]);S.heroes[0].hp=S.heroes[0].mhp=900;
  assert.strictEqual(L.intent(S,S.foes[1]).k,'blast');assert.strictEqual(L.intentTxt(S,S.foes[0]),'Asleep, but likely to die of poison this round, and to burst.','the sleeper\'s own card');const Z=plain(S);Z.foes[0].hp=50;assert.strictEqual(L.intent(Z,Z.foes[0]).k,'asleep','a sleeper that will live through the round');Z.mode='explore';Z.foes[0].hp=1;assert.strictEqual(L.intent(Z,Z.foes[0]).k,'asleep','between fights nothing runs');assert(act(S,{t:'end'}));assert.strictEqual(S.foes.length,0,'both are gone');assert.strictEqual(S.heroes[0].hp,900,'the burst reaches no hero')
  // its threat area: a sleeper that poison will kill first doesn't stand in the way, one that lives does
  const T=fight(hall,[['knight',3,8]],[['goblin',6,8,{g:2,awake:false,hp:1,st:{poison:2,pd:3}}],['goblin',8,8]]),go=()=>L.threat(T,T.foes[1]).go;same([L.intent(T,T.foes[1]).x,L.intent(T,T.foes[1]).y],[4,8]);assert(go().includes(I(5,8))&&go().includes(I(6,8)),'the way past a sleeper that dies is drawn');
  T.foes[0].hp=50;assert(!go().includes(I(6,8)),'a sleeper that lives still blocks')});
test('heals count only the health a hit really took: Drain, lifesteal and a vampiric elite never heal from a blow past the last point',()=>{
  let S=fight(hall,[['warlock',5,8]],[['goblin',8,8,{hp:1}],['goblin',12,8]]);const w=S.heroes[0];w.hp=10;assert(skill(S,'h0','drain',8,8));assert.strictEqual(w.hp,11,'a Drain that takes 1 heals half of 1, rounded up');
  S=fight(hall,[['warlock',5,8]],[['goblin',8,8,{hp:60}]]);S.heroes[0].hp=10;assert(skill(S,'h0','drain',8,8));assert.strictEqual(S.heroes[0].hp,10+Math.ceil((60-S.foes[0].hp)/2),'a Drain that takes it all heals half of it');
  for(let i=0;i<20;i++){S=fight(hall,[['knight',5,8]],[['goblin',6,8,{hp:1}],['goblin',12,8]]);const k=S.heroes[0];k.eq.trinket={id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{leech:20}};k.hp=10;assert(skill(S,'h0','strike',6,8));assert(k.hp<=11,'lifesteal from a 1 HP foe heals 20% of 1, so at most 1')}
  S=fight(hall,[['knight',3,8]],[['goblin',4,8,{el:'vampiric',hp:20,dmg:9}],['goblin',12,8]]);S.heroes[0].hp=3;act(S,{t:'end'});assert(S.heroes[0].down);assert.strictEqual(S.foes[0].hp,23,'it heals by the 3 it took, not the 7 it hit for')});
test('a hero lifted in the round they lay down in waits for the next round to act',()=>{
  // down when the fight begins
  let S=fight(yard,[['knight',4,6],['rogue',6,6]],[['goblin',10,6,{awake:false}]]),r=S.heroes[1];S.mode='explore';fall(r);
  assert(act(S,{t:'move',h:'h0',x:5,y:6}));assert.strictEqual(S.mode,'combat');assert(skill(S,'h0','revive',6,6));assert(!r.down);let b=JSON.stringify(S);assert(!act(S,{t:'move',h:'h1',x:7,y:6}),'no step left');assert.strictEqual(JSON.stringify(S),b);
  // felled by a rune on their own move
  const g=L.cellsWithin(6,6,1,true).find(([x,y])=>y!==6);S=fight(yard,[['rogue',5,6],['knight',7,6]],[['goblin',...g]]);r=S.heroes[0];S.traps=[I(6,6)];r.hp=1;
  assert(act(S,{t:'move',h:'h0',x:6,y:6}));assert(r.down);assert(skill(S,'h1','revive',6,6));assert(!r.down);same(at(r),[6,6]);b=JSON.stringify(S);assert(!skill(S,'h0','stab',...g),'no AP left');assert.strictEqual(JSON.stringify(S),b)});
test('Backstab’s flank bonus needs another hero next to the foe, not two hexes off',()=>{const hit=(x,y)=>{const S=fight(yard,[['rogue',5,6],['knight',x,y]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));return 60-S.foes[0].hp};
  assert(L.hd(7,6,6,6)===1&&L.hd(8,6,6,6)===2);assert.strictEqual(hit(7,6),hit(12,9)+L.skOf(L.mkHero('a','x','rogue'),'stab').flank);assert.strictEqual(hit(8,6),hit(12,9))});
test('a flanking blow shows “flank” on the foe, a blow without the bonus does not',()=>{const shown=(x,y)=>{const S=fight(yard,[['rogue',5,6],['knight',x,y]],[['goblin',6,6]]);assert(skill(S,'h0','stab',6,6));return S.fx.filter(f=>f.s==='flank').map(f=>[f.x,f.y])};
  same(shown(7,6),[[6,6]]);same(shown(12,9),[])});
test('once the Warden falls, the foes left standing never get another turn',()=>{const S=fight(hall,[['knight',5,8],['mage',3,8]],[['warden',6,8,{hp:1}],['goblin',7,8]]);assert(skill(S,'h0','strike',6,8));same([S.phase,S.mode],['won','combat']);
  const b=JSON.stringify(S);assert(!act(S,{t:'end'}));assert.strictEqual(JSON.stringify(S),b)});
test('the stairs are one hex: a hero in their row or column but off them is refused',()=>{for(const [x,y] of[[5,8],[9,6]]){const S=fight(yard,[['knight',x,y]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:9,y:8}];const was=JSON.stringify(S);
  assert(!act(S,{t:'descend',h:'h0'}),x+','+y);assert.strictEqual(JSON.stringify(S),was)}});
test('a foe that can get no closer stays put, and its card says it waits',()=>{const al=[[4,7],[5,7]].find(([x,y])=>L.hd(x,y,4,8)===1&&L.hd(x,y,5,8)===1),S=fight([...hall,al],[['knight',2,8]],[['goblin',3,8],['goblin',4,8],['goblin',5,8]]),f=S.foes[2];S.heroes[0].hp=S.heroes[0].mhp=900;
  assert(/can’t get any closer/.test(L.intentTxt(S,f)),L.intentTxt(S,f));act(S,{t:'end'});same(at(f),[5,8],'not into the nook beside it, which is no nearer')});
test('heroes join in the party room only, and six at most',()=>{const S=room();assert(L.apply(S,'cat',{t:'add',cls:'mage',name:'C2'}));const b=JSON.stringify(S);assert(!L.apply(S,'dan',{t:'add',cls:'mage',name:'D1'}),'a seventh');assert.strictEqual(JSON.stringify(S),b);
  assert(L.apply(S,'ann',{t:'rm',id:byName(S,'C2')})&&L.apply(S,'ann',{t:'start'}));for(const phase of['play','won','lost']){S.phase=phase;const r=JSON.stringify(S);assert(!L.apply(S,'ann',{t:'add',cls:'mage',name:'A3'}),phase);assert.strictEqual(JSON.stringify(S),r)}});
test('a hero who sets out alone is told of their extra AP, a party of two is not',()=>{for(const n of[1,2]){const S=L.newState('t','p0');for(let i=0;i<n;i++)L.apply(S,'p0',{t:'add',cls:'knight',name:'K'+i});assert(L.apply(S,'p0',{t:'start'}));
  assert.strictEqual(S.log.some(l=>l.t===`Alone, K0 gets ${L.apMax(1)} AP a round instead of ${L.apMax(2)}.`),n===1,n+' heroes')}});
test('a foe on its last hit point still stands in the way: Revive does not lift a body past it',()=>{const S=fight(hall,[['knight',5,8],['rogue',6,8],['mage',4,8]],[['goblin',6,8,{hp:1}]]);fall(S.heroes[1]);assert(skill(S,'h0','revive',6,8));same(at(S.heroes[1]),[3,8],'not behind the foe at 7,8');apart(S)});
test('End turn is refused outside a fight',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',12,9,{awake:false}]]);S.mode='explore';const b=JSON.stringify(S);assert(!act(S,{t:'end'}));assert.strictEqual(JSON.stringify(S),b)});
test('a foe far off that can make only one step this turn still makes it',()=>{const S=fight(row(8,2,24),[['knight',2,8]],[['goblin',20,8],['goblin',18,8],['goblin',4,8]]),f=S.foes[0];S.heroes[0].hp=S.heroes[0].mhp=900;act(S,{t:'end'});same(at(f),[19,8])});
test('a foe that can only get so close this turn gets there in the fewest steps',()=>{const al=[[8,7],[9,7]].find(([x,y])=>L.hd(x,y,8,8)===1&&L.hd(x,y,9,8)===1),S=fight([...hall,al],[['knight',2,8]],[['goblin',10,8],['goblin',8,8]]),f=S.foes[0];S.heroes[0].hp=S.heroes[0].mhp=900;
  assert.strictEqual(L.hd(...al,10,8),2);act(S,{t:'end'});same(at(f),[9,8],'one step, not two into the nook, which is no nearer')});
test('a foe that can get no closer does not step on a rune that brings it no nearer either',()=>{const al=[[4,7],[5,7]].find(([x,y])=>L.hd(x,y,4,8)===1&&L.hd(x,y,5,8)===1),S=fight([...hall,al],[['knight',2,8]],[['goblin',3,8],['goblin',4,8],['goblin',5,8]]),f=S.foes[2];S.heroes[0].hp=S.heroes[0].mhp=900;S.traps=[I(...al)];
  act(S,{t:'end'});same(at(f),[5,8]);assert.strictEqual(f.hp,60)});
test('a shaman never mends a foe that died earlier in the round',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6,{hp:3,st:{poison:2,pd:5}}],['shaman',8,6]]);S.heroes[0].hp=S.heroes[0].mhp=900;act(S,{t:'end'});
  assert(S.log.some(l=>l.t==='Goblin succumbs to poison.'));assert(!S.foes.some(f=>f.id==='f0'),'it stays dead');assert(!S.log.some(l=>/ mends /.test(l.t)))});
test('a shaman mends a foe on its last hit point',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6,{hp:1}],['shaman',8,6]]);S.heroes[0].hp=S.heroes[0].mhp=900;assert.strictEqual(L.intent(S,S.foes[1]).k,'mend');act(S,{t:'end'});
  assert(S.foes[0].hp>1,'still on 1 HP');assert(S.log.some(l=>l.t==='Goblin shaman mends the goblin.'),S.log.map(l=>l.t).join(' | '))});
test('poison that leaves a resting foe on 1 HP does not kill it',()=>{const S=fight(hall,[['knight',2,8]],[['goblin',3,8],['goblin',12,8,{awake:false,g:2,hp:4,st:{poison:2,pd:3}}]]);S.heroes[0].hp=S.heroes[0].mhp=900;act(S,{t:'end'});
  const f=S.foes.find(f=>f.id==='f1');assert(f&&f.hp===1,JSON.stringify(f));assert(!S.log.some(l=>/succumbs/.test(l.t)))});
test('waking other foes on a floor with a vault does not announce the vault',()=>{const S=L.newState('t','p0');L.apply(S,'p0',{t:'add',cls:'knight'});assert(act(S,{t:'start'}));let s=0;do{S.seed=S.lseed=S.useed=++s;L.populate(S)}while(S.vault<0||!S.foes.some(f=>f.g!==S.vault));
  const g=S.foes.find(f=>f.g!==S.vault).g;S.foes.forEach(f=>f.awake=false);S.mode='explore';S.log=[];assert(L.wake(S,new Set(S.foes.filter(f=>f.g===g).map(f=>I(f.x,f.y)))));
  assert(S.foes.every(f=>f.awake===(f.g===g)),'the guards sleep on');assert(!S.log.some(l=>/treasure vault/.test(l.t)),S.log.map(l=>l.t)+'')});
test('a player moves only their own heroes',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';const b=JSON.stringify(S);
  for(const [u,h] of[['p0','h1'],['p1','h0'],['p0','h9'],['p0',undefined]])assert(!L.apply(S,u,{t:'move',h,x:6,y:6}),u+' '+h);assert.strictEqual(JSON.stringify(S),b);assert(L.apply(S,'p1',{t:'move',h:'h1',x:6,y:7}))});
test('a foe far off walks its full pace toward the party',()=>{const S=fight(row(8,2,24),[['knight',2,8]],[['brute',23,8],['goblin',4,8]]),f=S.foes[0],mv=L.foeMv(f);S.heroes[0].hp=S.heroes[0].mhp=900;assert(mv>1);act(S,{t:'end'});same(at(f),[23-mv,8])});
test('a player who has ended their turn moves no more that round, while the others still can',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';assert(act(S,{t:'end'}));const b=JSON.stringify(S);
  assert(!act(S,{t:'move',h:'h0',x:6,y:6}));assert.strictEqual(JSON.stringify(S),b);assert(L.apply(S,'p1',{t:'move',h:'h1',x:6,y:7}))});
test('the last hero falling on a rune ends the run without an enemy turn',()=>{const S=fight(hall,[['mage',3,8]],[['goblin',12,8]]);S.traps=[I(4,8)];S.heroes[0].hp=1;assert(act(S,{t:'move',h:'h0',x:4,y:8}));
  assert.strictEqual(S.phase,'lost');assert(!S.log.some(l=>/Enemy turn/.test(l.t)),S.log.map(l=>l.t)+'')});
test('a foe with two heroes equally near and equally hurt goes for the first of the party',()=>{for(const [a,b] of[[7,9],[9,7]]){const S=fight(hall,[['knight',a,8],['mage',b,8]],[['goblin',8,8]]);assert.strictEqual(L.intent(S,S.foes[0]).at.n,'H0',a+' '+b)}});
test('a player who has ended their turn can not end it again: the second press is refused and changes nothing',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';assert(act(S,{t:'end'}));const b=JSON.stringify(S);assert(!act(S,{t:'end'}));assert.strictEqual(JSON.stringify(S),b)});
test('the way down is refused during a fight, also from the stairs',()=>{const S=fight(yard,[['knight',9,8]],[['goblin',4,4]]);S.loot=[{k:'stairs',x:9,y:8}];const was=JSON.stringify(S);assert(!act(S,{t:'descend',h:'h0'}));assert.strictEqual(JSON.stringify(S),was);S.mode='explore';S.foes=[];assert(act(S,{t:'descend',h:'h0'}),'out of the fight it goes')});
test('a move onto the hex the hero stands on is refused and costs nothing, in a fight or out of one',()=>{for(const mode of['combat','explore']){const S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);S.mode=mode;assert.strictEqual(L.paths(S,S.heroes[0]).d[I(5,6)],0);const b=JSON.stringify(S);assert(!act(S,{t:'move',h:'h0',x:5,y:6}),mode);assert.strictEqual(JSON.stringify(S),b)}});
test('no way leads through a foe or over floor nobody has seen',()=>{let S=fight(hall,[['knight',3,8]],[['goblin',6,8,{awake:false}]]);S.mode='explore';assert.strictEqual(L.paths(S,S.heroes[0]).d[I(7,8)],-1,'the foe fills the hall');assert(!act(S,{t:'move',h:'h0',x:7,y:8}));
  S=fight(hall,[['knight',3,8]],[]);S.mode='explore';S.seen=S.seen.split('').map((c,i)=>i===I(8,8)?'0':c).join('');const P=L.paths(S,S.heroes[0]);same([P.d[I(7,8)],P.d[I(8,8)],P.d[I(9,8)]],[4,-1,-1]);assert(!act(S,{t:'move',h:'h0',x:9,y:8}))});
test('the way back from every hex a hero can reach ends on the hero and stops there, as the page walks it',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',12,9]]);S.mode='explore';const s=I(5,6),P=L.paths(S,S.heroes[0]);let n=0;
  P.d.forEach((d,k)=>{if(d<=0)return;const way=[];for(let c=k;c>=0&&way.length<=d+1;c=P.p[c])way.unshift(c);assert.strictEqual(way.length,d+1,'hex '+k);assert.strictEqual(way[0],s);n++});assert(n>20,n+' hexes')});
test('a new party room has seed 1, which the page reads as no run played yet; a run brings its own',()=>{const S=room();assert.strictEqual(S.seed,1);assert(L.apply(S,'ann',{t:'start'}));assert.notStrictEqual(S.seed,1)});
test('a skill with range needs a clear line to a foe two hexes off: through a wall it is refused',()=>{const S=fight([[3,8],[5,8]],[['mage',3,8]],[['goblin',5,8]]);assert(!L.sees(L.mapOf(S),3,8,5,8));assert(!L.validTarget(S,S.heroes[0],'bolt',5,8));const b=JSON.stringify(S);assert(!skill(S,'h0','bolt',5,8));assert.strictEqual(JSON.stringify(S),b)});
test('the way down is refused for another player’s hero or one that is not there, and changes nothing',()=>{const S=fight(yard,[['knight',7,6]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:7,y:6}];const was=JSON.stringify(S);assert(!L.apply(S,'p1',{t:'descend',h:'h0'}));assert(!act(S,{t:'descend',h:'h9'}));assert.strictEqual(JSON.stringify(S),was)});
test('going down heals, but never past full health',()=>{const S=fight(yard,[['knight',7,6],['mage',8,6]]);S.mode='explore';S.foes=[];S.loot=[{k:'stairs',x:7,y:6}];S.heroes[1].hp=1;assert(act(S,{t:'descend',h:'h0'}));const [k,g]=S.heroes;assert.strictEqual(k.hp,k.mhp,'full stays full');assert(g.hp>1&&g.hp<=g.mhp,g.hp+'/'+g.mhp)});
test('a foe on its last hit point still has its turn, also when poison has just left it there',()=>{for(const st of[{},{poison:1,pd:3}]){const S=fight(hall,[['knight',5,8]],[['goblin',6,8,{hp:1+(st.pd||0),dmg:10,st}]]),h=S.heroes[0],hp=h.hp;
  assert.strictEqual(L.intent(S,S.foes[0]).k,'go');assert(act(S,{t:'end'}));assert.strictEqual(S.foes[0].hp,1);assert(h.hp<hp,'it strikes')}});
test('the Warden’s call is in the log only when servants come',()=>{for(const open of[true,false]){let came=0;for(let r=1;r<=9;r++){const S=fight(open?yard:[[4,4],[11,8]],[['knight',4,4]],[['warden',11,8,{hp:900,mhp:900}]]);S.heroes[0].hp=S.heroes[0].mhp=900;S.round=r;act(S,{t:'end'});
  const n=S.foes.length-1;if(n)came++;assert(open||n===0,'no hex is free: '+n);assert.strictEqual(S.log.filter(l=>/calls up its servants/.test(l.t)).length,n?1:0,open+' round '+r)}assert(!open||came,'in some round servants come')}});
test('when poison fells the last hero the run is over before any foe has its turn, as its card says',()=>{const S=fight(hall,[['knight',5,8]],[['goblin',6,8,{hp:2,st:{poison:1,pd:3}}]]),h=S.heroes[0],f=S.foes[0];h.hp=2;h.st={poison:1,pd:5};
  assert.strictEqual(L.intent(S,f).k,'none');act(S,{t:'end'});assert.strictEqual(S.phase,'lost');assert.strictEqual(f.hp,2,'its own poison did not run')});
test('a player who has ended their turn uses no skill that round either, while the others still can',()=>{const S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',6,6]]);S.heroes[1].owner='p1';assert(act(S,{t:'end'}));const b=JSON.stringify(S);
  assert(!skill(S,'h0','strike',6,6));assert.strictEqual(JSON.stringify(S),b);assert(L.apply(S,'p1',{t:'skill',h:'h1',s:'bolt',x:6,y:6}))});
test('a hero can not use another class’s skill, and the try changes nothing',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6]]),h=S.heroes[0];h.ap=9;const b=JSON.stringify(S);let n=0;
  for(const c in L.CL)for(const id of L.CL[c].sk)if(!L.CL[h.cls].sk.includes(id)){n++;for(const [x,y] of[[6,6],[5,6],[7,7]])assert(!skill(S,'h0',id,x,y),id+' at '+x+','+y)}
  assert(n>10,'skills tried: '+n);assert.strictEqual(JSON.stringify(S),b)});
test('Prayer is worth asking about for a wounded ally at the very edge of its area, and heals them there',()=>{const S=fight(row(8,2,24),[['cleric',3,8],['knight',4,8]],[['goblin',24,8]]),[c,k]=S.heroes,a=L.skOf(c,'prayer').aoe;k.x=3+a;k.hp=10;
  assert.strictEqual(L.hd(c.x,c.y,k.x,k.y),a);assert(L.useful(S,c,'prayer'));assert(skill(S,'h0','prayer',3,8));assert(k.hp>10,'healed: '+k.hp)});
test('a hero felled by the blast of the foe they struck stays down, however big the blow and its lifesteal',()=>{const S=fight(hall,[['knight',5,8],['mage',2,8]],[['goblin',6,8,{...boom,hp:100,mhp:100}],['goblin',12,8]]),k=S.heroes[0];Object.assign(k,{hp:1,pow:200});
  k.eq.trinket={id:'a',slot:'trinket',base:'x',rar:0,ilvl:1,n:'x',af:[],st:{leech:20}};assert(skill(S,'h0','strike',6,8));assert.strictEqual(bursts(S),1);assert(k.down&&k.hp===0,'no lifesteal from beyond');apart(S)});
test('End turn question: AP for one more skill in reach still counts',()=>{const S=fight(yard,[['knight',5,6]],[['goblin',6,6]]),h=S.heroes[0];h.mp=0;h.ap=L.skOf(h,'strike').ap;assert(L.canStill(S,h))});
test('Hold the line is worth asking about while a foe is as near as its text says, and not one step further',()=>{const n=+/within (\d+)/.exec(L.skTxt(L.mkHero('a','x','knight'),'hold'))[1],asks=d=>{const S=fight(lane,[['knight',4,8]],[['goblin',4+d,8]]);return L.useful(S,S.heroes[0],'hold')};assert(asks(n),'within '+n);assert(!asks(n+1),'one step further')});
test('the Warden’s card names both heroes it would cleave, the one and the other',()=>{const S=fight(hall,[['mage',5,8],['rogue',7,8]],[['warden',6,8,{hp:900,mhp:900}]]),[a,b]=S.heroes,f=S.foes[0],t=L.intentTxt(S,f);assert(t.includes(`attack H0 for ${L.heroTakes(a,f.dmg)} and H1 for ${L.heroTakes(b,f.dmg)} damage`),t)});
test('the end of a fight heals the living some, never past full health',()=>{const S=fight(hall,[['knight',5,8],['mage',3,8]],[['goblin',6,8,{hp:1}]]),[k,g]=S.heroes;k.hp=5;g.hp=g.mhp-1;
  assert(skill(S,'h0','strike',6,8));assert.strictEqual(S.mode,'explore');assert(k.hp>5&&k.hp<=k.mhp,k.hp+'/'+k.mhp);assert.strictEqual(g.hp,g.mhp,'one short of full ends full')});
test('a hero who lay down through a whole enemy turn and is lifted waits for the next round too',()=>{const S=fight(yard,[['knight',5,6],['rogue',6,6]],[['goblin',12,9,{st:{root:9}}]]),r=S.heroes[1];fall(r);
  assert(act(S,{t:'end'}));same([S.mode,S.round,r.down],['combat',2,true]);assert(skill(S,'h0','revive',6,6));assert(!r.down);const b=JSON.stringify(S);assert(!act(S,{t:'move',h:'h1',x:7,y:6}),'no step left');assert.strictEqual(JSON.stringify(S),b);
  assert(act(S,{t:'end'}));assert.strictEqual(S.round,3);assert(act(S,{t:'move',h:'h1',x:7,y:6}),'the round after, they walk')});
test('End turn question: a step that can only end on an ally is not worth asking about, a free hex beside one is, on every row',()=>{for(const y of[7,8]){
  let S=fight(row(y,5,6),[['knight',5,y],['knight',6,y]],[['goblin',12,2]]);assert(L.paths(S,S.heroes[0]).d[I(6,y)]>0,'the way leads onto the ally');assert(!L.canStill(S,S.heroes[0]),'row '+y+': nowhere to stop');
  S=fight([...row(y,5,6),[6,y+1]],[['knight',5,y],['knight',6,y+1]],[['goblin',12,2]]);assert(L.canStill(S,S.heroes[0]),'row '+y+': the free hex counts')}});
test('a step in a fight costs a point of move: after a walk only what is left can be walked that round',()=>{const cls=Object.keys(L.CL).sort((a,b)=>L.CL[b].mv-L.CL[a].mv)[0],S=fight(row(8,2,16),[[cls,2,8]],[['goblin',16,8]]),h=S.heroes[0],mv=h.mv;assert(mv>1);
  assert(act(S,{t:'move',h:'h0',x:3,y:8}));same([h.x,h.mp],[3,mv-1]);const b=JSON.stringify(S);assert(!act(S,{t:'move',h:'h0',x:4+h.mp,y:8}),'a step past what is left');assert.strictEqual(JSON.stringify(S),b);
  assert(act(S,{t:'move',h:'h0',x:3+h.mp,y:8}));assert.strictEqual(h.mp,0);assert(!L.paths(S,h).d.some(d=>d>0),'no step left at all')});
test('Shadowstep onto a chest opens it and onto a shrine touches it, as a walk there does',()=>{const S=fight(yard,[['rogue',5,6]],[['goblin',12,9]]);S.loot=[{k:'chest',x:7,y:6}];assert(skill(S,'h0','step',7,6));assert(S.loot[0].used);assert.strictEqual(S.found&&S.found.h,'h0');
  const T=fight(yard,[['rogue',5,6]],[['goblin',12,9]]),r=T.heroes[0];T.loot=[{k:'shrine',x:7,y:6}];r.hp=1;assert(skill(T,'h0','step',7,6));assert(T.loot[0].used&&r.hp>1);assert(T.log.some(l=>/touches the shrine/.test(l.t)))});
test('End turn question: a foe on its last hit point in reach of an area skill still counts, a dead one does not',()=>{const S=fight(yard,[['mage',5,6]],[['goblin',6,6,{hp:1}]]),g=S.heroes[0];
  for(const id of['nova','fireball'])assert(L.useful(S,g,id),id);S.foes[0].hp=0;for(const id of['nova','fireball'])assert(!L.useful(S,g,id),id+', nobody left')});
test('the card of a foe on its last hit point whose turn never comes as the run is lost first: it waits, no blast takes it',()=>{const S=fight(hall,[['knight',5,8]],[['goblin',6,8,{dmg:99}],['goblin',4,8,{hp:1}]]),f=S.foes[1];
  assert(L.intent(S,S.foes[0]).hits[0].down);assert.strictEqual(L.intent(S,f).k,'none');assert.strictEqual(L.intentTxt(S,f),'Likely to wait.');assert(act(S,{t:'end'}));assert.strictEqual(S.phase,'lost');assert(S.foes.includes(f)&&f.hp===1)});
test('a foe that can reach a hex it strikes from this turn goes there and strikes, wherever it starts',()=>{let n=0;for(const kind of['goblin','brute'])for(const[x,y]of yard){if(x===6&&y===6)continue;
  const S=fight(yard,[['knight',6,6]],[[kind,x,y]]),h=S.heroes[0],f=S.foes[0];h.hp=h.mhp=900;if(!L.foeSteps(S,f).q.some(c=>L.fcanHit(S,f,c%W,(c/W)|0,h)))continue;n++;
  assert(act(S,{t:'end'}));assert(L.fcanHit(S,f,f.x,f.y,h)&&h.hp<900,`${kind} from ${x},${y} stops at ${f.x},${f.y}`)}assert(n>12,'starts in reach: '+n)});
test('a ranged foe that can reach a hex it can shoot from goes there and shoots: a hex in range but behind a wall does not count',()=>{const wall=[[8,5],[8,6],[8,7],[10,7],[6,8]].map(([x,y])=>I(x,y)),pen=yard.filter(([x,y])=>!wall.includes(I(x,y)));let n=0,blind=0;
  for(const kind of Object.keys(L.FO).filter(k=>L.FO[k].r>1))for(const[hx,hy]of[[5,6],[11,6],[7,8]])for(const[x,y]of pen){if(x===hx&&y===hy)continue;
    const S=fight(pen,[['knight',hx,hy]],[[kind,x,y]]),h=S.heroes[0],f=S.foes[0],q=L.foeSteps(S,f).q;h.hp=h.mhp=900;if(!q.some(c=>L.fcanHit(S,f,c%W,(c/W)|0,h))||L.intent(S,f).k!=='go')continue;n++;
    if(q.some(c=>L.hd(c%W,(c/W)|0,hx,hy)<=L.FO[kind].r&&!L.fcanHit(S,f,c%W,(c/W)|0,h)))blind++;
    assert(act(S,{t:'end'}));assert(L.fcanHit(S,f,f.x,f.y,h)&&h.hp<900,`${kind} from ${x},${y}, hero at ${hx},${hy}: stops at ${f.x},${f.y}`)}
  assert(n>50&&blind>20,`starts in reach: ${n}, of them with a hex in range but out of sight on the way: ${blind}`)});
test('a sleeper that a burst kills before its round dies once: its poison never ticks on the body, and its card says the blast takes it',()=>{
  const S=fight(hall,[['knight',3,8]],[['goblin',9,8,{g:2,awake:false,hp:1,el:'explosive',st:{poison:2,pd:3}}],['bat',10,8,{g:3,awake:false,hp:1,st:{poison:2,pd:3}}]]),b=S.foes[1],name=L.foeName(b);S.heroes[0].hp=S.heroes[0].mhp=900;
  assert.strictEqual(L.intent(S,b).k,'blast');assert.strictEqual(L.intentTxt(S,b),'Likely to be caught in a blast before it acts.');assert(act(S,{t:'end'}));
  same(S.log.filter(l=>l.t.startsWith(name)).map(l=>l.t),[name+' is caught in the blast.']);assert.strictEqual(S.foes.length,0);assert.strictEqual(S.heroes[0].hp,900)});
test('a hero down when a fight begins and lifted in its first round has no AP for a skill that round either',()=>{
  const S=fight(yard,[['knight',4,6],['rogue',6,6]],[['goblin',10,6,{awake:false}]]),r=S.heroes[1];S.mode='explore';fall(r);
  assert(act(S,{t:'move',h:'h0',x:5,y:6}));assert.strictEqual(S.mode,'combat');assert(skill(S,'h0','revive',6,6));assert(!r.down);
  assert.strictEqual(r.ap,0);for(const id of L.CL[r.cls].sk)assert(!L.skillOk(S,r,id),id);assert(!L.canStill(S,r),'the End turn question leaves them out');const b=JSON.stringify(S);assert(!skill(S,'h1','step',8,6),'Shadowstep');assert.strictEqual(JSON.stringify(S),b)});
test('a hero with no AP left can not Revive either, and the body stays down',()=>{const S=fight(hall,[['knight',5,8],['rogue',6,8]],[['goblin',12,8]]),[k,r]=S.heroes;fall(r);k.ap=0;const b=JSON.stringify(S);
  assert(!L.skillOk(S,k,'revive'));assert(!skill(S,'h0','revive',6,8));assert.strictEqual(JSON.stringify(S),b);assert(r.down)});
test('no skill is free: with no AP left a hero can use none of its class’s skills, even at a target it could hit',()=>{for(const c of Object.keys(L.CL)){const S=fight(yard,[[c,5,6],['knight',6,6]],[['goblin',5,7]]),h=S.heroes[0];S.heroes.forEach(x=>x.hp--);h.ap=0;
  for(const id of L.CL[c].sk){const t=yard.find(([x,y])=>L.validTarget(S,h,id,x,y));assert(t,c+' '+id+': a target');assert(!L.skillOk(S,h,id),c+' '+id);const b=JSON.stringify(S);assert(!skill(S,'h0',id,...t),c+' '+id);assert.strictEqual(JSON.stringify(S),b)}}});
test('a stunned foe’s card draws no threat area, and it does lose its turn: it stays put and hits nobody',()=>{const S=fight(hall,[['knight',4,8]],[['goblin',5,8]]),h=S.heroes[0],f=S.foes[0];h.hp=h.mhp=900;
  const T=plain(S);assert(L.threat(T,T.foes[0]).hit.includes(I(4,8)),'unstunned, it threatens the knight');assert(skill(S,'h0','bash',5,8));assert(f.st.stun>0);
  assert.strictEqual(L.intent(S,f).k,'stun');assert.strictEqual(L.intentTxt(S,f),'Stunned, so it loses its coming turn.');same(L.threat(S,f),{go:[],hit:[]});
  assert(act(S,{t:'end'}));same(at(f),[5,8]);assert.strictEqual(h.hp,900);assert(!f.st.stun&&L.threat(S,f).hit.includes(I(4,8)),'the stun is over, so the area is back')});
test('the Bone Warden calls a servant onto the hex of a foe that died earlier that round',()=>{const S=fight(hall,[['knight',3,8]],[['goblin',7,8,{hp:2,st:{poison:2,pd:2}}],['warden',6,8]]),h=S.heroes[0];h.hp=h.mhp=900;
  const r=[1,2,3,4,5,6,7,8,9].find(r=>{const T=plain(S);T.round=r;return L.intent(T,T.foes[1]).calls>1});assert(r,'a round it calls more than one');S.round=r;
  assert(act(S,{t:'end'}));assert(S.log.some(l=>l.t==='Goblin succumbs to poison.'),'the goblin dies first');const calls=S.foes.filter(f=>f.kind==='goblin');
  assert(calls.length>1&&calls.some(f=>f.x===7&&f.y===8),'the dead goblin’s hex is free for a servant: '+JSON.stringify(calls.map(at)));apart(S)});
test('the log keeps its newest lines: once full, each new line pushes out the oldest, never one in the middle',()=>{const S=fight(hall,[['knight',4,8]],[['goblin',5,8,{hp:900,mhp:900}]]),h=S.heroes[0];h.hp=h.mhp=1e6;let dropped=0;
  for(let r=0;r<40;r++){const old=[...S.log];assert(act(S,{t:'end'}));const kept=old.filter(e=>S.log.includes(e));dropped+=old.length-kept.length;
    assert(kept.every((e,i)=>e===old[old.length-kept.length+i]),'what stays is the newest part of the old log');assert(kept.every((e,i)=>e===S.log[i]),'and comes first, in order')}
  assert(dropped>20,'lines dropped: '+dropped)});
test('a held foe whose poison takes exactly its last hit point does not stand in the way on the card of the foe behind it, as in the real turn',()=>{
  for(const o of[{st:{root:1,poison:1,pd:2},hp:2},{st:{stun:1,poison:1,pd:4},hp:4},{g:2,awake:false,hp:3,st:{poison:2,pd:3}}]){const S=fight(hall,[['knight',3,8]],[['goblin',7,8,o],['goblin',8,8]]),f=S.foes[1],T=plain(S),go=X=>L.threat(X,X.foes[X.foes.length-1]).go.sort((a,b)=>a-b);S.heroes[0].hp=S.heroes[0].mhp=900;T.foes.splice(0,1);
    same(go(S),go(T),'drawn as if it were not there: '+JSON.stringify(o));assert(go(S).includes(I(6,8))&&go(S).includes(I(7,8)),JSON.stringify(o));const it=L.intent(S,f);
    assert(act(S,{t:'end'}));assert(!S.foes.some(x=>x.id==='f0'),'it dies of poison first: '+JSON.stringify(o));same(at(f),[it.x,it.y])}});
test('an area skill that fells an explosive foe with exactly its last hit point: its burst on the foe beside it is on the card',()=>{
  for(const swap of[false,true]){const fs=[['goblin',7,8,{el:'explosive',dmg:6}],['brute',8,8,{hp:25}]],S=fight(row(8,2,14),[['mage',3,8]],swap?fs.reverse():fs),h=S.heroes[0],e=S.foes.find(f=>f.el),b=S.foes.find(f=>f.kind==='brute');
    e.hp=e.mhp=L.preview(S,h,'fireball',e,[7,8]).d;const p=L.preview(S,h,'fireball',b,[7,8]),say=L.previewTxt(S,h,'fireball',b,[7,8]),real=loss(S,'fireball',[7,8])[S.foes.indexOf(b)];
    assert(p.b>0&&/with a burst/.test(say),say);assert.strictEqual(Math.min(p.d,b.hp),real,say);assert.strictEqual(p.kills==='yes',real>=b.hp,say)}});
test('a round is never called for silence when no action has a time yet, as in an older party save',()=>{const IDLE=120000,S=fight(yard,[['knight',5,6],['mage',5,7]],[['goblin',12,9]]);S.heroes[1].owner='p1';fall(S.heroes[0]);S.at=0;const b=JSON.stringify(S);
  assert(!act(S,{t:'force',now:IDLE*9}));assert.strictEqual(JSON.stringify(S),b);S.at=1;assert(act(S,{t:'force',now:IDLE*9}),'with a time it is')});
test('aiming a skill that does not exist finds no hex',()=>{const S=fight(row(8,2,14),[['mage',2,8]],[['goblin',6,8]]);assert.strictEqual(L.aimAt(S,S.heroes[0],'nope',S.foes[0]),null)});
console.log('PASS: fallen heroes, resting foes, lone heroes, players who leave, giving up, the party room and the End turn question, elites, intents and damage previews');

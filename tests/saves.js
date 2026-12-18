// Real saves of every shipped version must load, keep what they hold and play on. Usage: node tests/saves.js   (exits non-zero on the first failure)
// The saves in tests/saves come from tests/make_saves.js. They stand for games people left open, so never change them to make this test pass
const assert=require('assert'),fs=require('fs'),path=require('path');const L=require('./logic.js');const B=require('./bot.js')(L);
const plain=o=>JSON.parse(JSON.stringify(o)),same=(a,b,m)=>assert.deepStrictEqual(plain(a),plain(b),m);
const test=(n,f)=>{f();console.log('ok  '+n)},DIR=path.join(__dirname,'saves'),ACTS=120;
// The shape of a saved state at save version v. Written down so that a new field cannot slip in without a new version
const SHAPE={v:4,
  state:'solo? v code by phase created seed floor mode round heroes foes loot seen ready log fx rev bag rc found traps vault haven tf lseed useed at f did away fc',
  hero:'id owner name cls lvl hp mhp pow arm mv x y ap mp cd st down up pick due items eq',
  foe:'id kind x y hp mhp dmg arm awake g st el?',
  loot:'k x y used?',item:'id slot base rar ilvl n af st w?',found:'n h items eq lost',eq:'weapon armor trinket',line:'t k',fx:'x y s c',
  'hero status':'guard? taunt? poison? pd? burn? bd?','foe status':'stun? root? vuln? poison? pd?'};// ?: not always there. solo is put on by the page, and taken off on load
const keys=o=>Object.keys(o),HELP=`
  The shape of a saved state has changed. Games people left open have the old one, so:
  1. node tests/make_saves.js <the revision that is live now>, if tests/saves has no file for it yet
  2. raise SAVEV in index.html, and give the field a default in migrate()
  3. bring SHAPE in tests/saves.js up to date, with the new version number`;
const PARTS=Object.fromEntries(keys(SHAPE).filter(k=>k!=='v').map(k=>{const w=SHAPE[k].split(' ');return[k,{all:new Set(w.map(x=>x.replace('?',''))),must:w.filter(x=>!x.endsWith('?'))}]}));
function shape(what,o,id){const{all,must}=PARTS[what],got=keys(o),add=got.filter(k=>!all.has(k)),gone=must.filter(k=>!(k in o));if(add.length||gone.length)assert.fail(`${id?id+': ':''}${what}: ${[add.length&&'new '+add.join(', '),gone.length&&'missing '+gone.join(', ')].filter(Boolean).join('; ')}.${HELP}`)}
// Everything in a state that has fields of its own
function shapes(S,id){const items=[...S.bag];shape('state',S,id);for(const h of S.heroes){shape('hero',h,id);shape('hero status',h.st,id);shape('eq',h.eq,id);items.push(...L.SLOTS.map(s=>h.eq[s]).filter(Boolean));for(const k of keys(h.cd))assert(L.SK[k],`${id}: hero cd: new ${k}.${HELP}`)}
  for(const f of S.foes){shape('foe',f,id);shape('foe status',f.st,id)}if(S.found){shape('found',S.found,id);items.push(...S.found.items)}
  for(const x of S.loot)shape('loot',x,id);for(const x of items)shape('item',x,id);for(const x of S.log)shape('line',x,id);for(const x of S.fx)shape('fx',x,id)}

test('the shape of a saved state is the one written down for this save version',()=>{assert.strictEqual(L.newState('t','p0').v,SHAPE.v,'SAVEV and SHAPE.v differ.'+HELP);
  for(let s=1;s<13;s++){const S=L.newState('t','p0');shapes(S,'a new game');for(const c in L.CL)assert(L.apply(S,'p0',{t:'add',cls:c,name:c}));shapes(S,'a new party');L.apply(S,'p0',{t:'start'});S.seed=S.lseed=S.useed=s;S.floor=1+s%3;L.populate(S);shapes(S,'a new floor');
    // Foes rarely lose track of the bot, so that is set up here: everyone awake, and one round goes by
    S.foes.forEach(f=>f.awake=true);S.mode='combat';S.round=1;assert(L.apply(S,'p0',{t:'end'}));shapes(S,'after a round');if(S.floor<3)assert(S.foes.some(f=>!f.awake),'a group far away dozes off')}});

const files=fs.readdirSync(DIR).filter(f=>f.endsWith('.json')).sort(),saves=files.flatMap(f=>{const j=JSON.parse(fs.readFileSync(path.join(DIR,f),'utf8'));return keys(j.states).map(n=>({id:`${j.rev}, ${n}`,S:j.states[n]}))});
const HERO=['id','owner','name','cls','lvl','hp','mhp','pow','arm','mv','x','y','down','items'],STATE=['code','phase','created','seed','floor','mode','round','heroes','foes','loot','seen','log'];
test(`${saves.length} saves of ${files.length} versions load with everything they had`,()=>{assert(files.length>=7&&saves.length>=49);for(const{id,S}of saves){const was=JSON.stringify(S),T=L.loadState(S);assert(T,id+': does not load');assert.strictEqual(JSON.stringify(S),was,id+': the input was changed');
    assert.strictEqual(T.v,SHAPE.v,id);assert.strictEqual(T.fc,'fc' in S?S.fc:0,id+': the fight counter');same(L.migrate(T),T,id+': migrating twice is not the same as once');shapes(T,id);
    for(const k of STATE)assert(k in S,`${id}: no ${k}`);for(const h of S.heroes)for(const k of HERO)assert(k in h,`${id}: no ${k}`);
    // Nothing that was there may differ. Only v moves on, solo is left to the page, and heroes may gain fields
    assert(!('solo' in T),id);for(const k of keys(S))if(!['v','solo','heroes'].includes(k))same(T[k],S[k],`${id}: ${k}`);assert.strictEqual(T.heroes.length,S.heroes.length);S.heroes.forEach((h,i)=>{for(const k of keys(h))same(T.heroes[i][k],h[k],`${id}: ${h.name}, ${k}`)})}
  const n=f=>saves.filter(({S})=>f(S)).length;console.log(`    ${n(S=>S.heroes.some(h=>h.items.length))} with old items, ${n(S=>S.mode==='combat'&&S.phase==='play'&&S.heroes.some(h=>h.down))} with fallen heroes in a fight, ${n(S=>S.foes.some(f=>f.el))} with elites, ${n(S=>S.heroes.some(h=>h.pick&&h.pick.length))} with open choices`)});
test('each of them plays on, by the same rules as a new game',()=>{let acts=0,ends=0;saves.forEach(({id,S},i)=>{const T=L.loadState(S),uids=[...new Set(S.heroes.map(h=>h.owner))],did=a=>assert(L.apply(T,uids[0],{t:a}),`${id}: ${a} was refused`);B.seedAll(99+i);
    const step=(S,a)=>{n++;B.check(S,a);shapes(S,id)};let n=0;B.check(T,'loading');
    try{if(T.phase==='play')assert.notStrictEqual(B.play(T,uids,ACTS,step),'stalled','a fight without an end')// and then, as after every run, the next one
      if(T.phase==='play')assert(n>=ACTS/2,`only ${n} actions, then nothing moved`);else{ends++;if(T.phase!=='lobby')did('lobby');did('start');const m=n;step(T,'start');B.play(T,uids,30,step);assert(n>m+9||T.phase!=='play','the next run does not get going')}
    }catch(e){if(!e.message.startsWith(id))e.message=`${id}: ${e.message}`;throw e}
    acts+=n;shapes(T,id);assert(L.loadState(T));same(L.migrate(T),T,`${id}: what was played on does not load as it is`)});
  console.log(`    ${acts} actions, ${ends} runs over and a new one started`);assert(acts>saves.length*30)});
test('a tab on an older page that writes on under the new number is still found out',()=>{const at=/^(b9a673e|7dc51af), six/;const two=saves.filter(s=>at.test(s.id));assert.strictEqual(two.length,2);for(const{id,S}of two){const gear=S.heroes.some(h=>Object.values(h.eq).some(Boolean));assert(gear,id);
    const a=plain(S);a.v=SHAPE.v;a.seed++;const T=L.loadState(a);assert(T,id);assert(T.heroes.every(h=>Object.values(h.eq).every(x=>!x)&&!h.up.length&&!h.pick.length),id+': gear of the last run');same([T.bag,T.lseed,T.useed],[[],a.seed,a.seed]);
    const b=plain(S);b.v=SHAPE.v;b.traps=[5];b.vault=b.haven=3;b.tf='1:1';const U=L.loadState(b);same([U.traps,U.vault,U.haven],[[],-1,-1],id);same(U.heroes[0].eq,S.heroes[0].eq)}});
test('a save from a newer version keeps its number',()=>{const T=L.loadState({...saves[0].S,v:SHAPE.v+1});assert(T&&T.v===SHAPE.v+1)});
console.log('PASS: saves of every shipped version');

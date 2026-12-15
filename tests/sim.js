// Rules smoke test: bot-plays many runs at every party size. Fails on any exception, a broken state or too many runs that never end.
// Usage: node tests/sim.js [runsPerSize=20] [sizes=1,2,3,4,5,6] [seed]   The seed is printed, so a failing run can be replayed
const L=require('./logic.js');const {W,I}=L;const CLS=Object.keys(L.CL);
const N=+process.argv[2]||20,SIZES=(process.argv[3]||'1,2,3,4,5,6').split(',').map(Number),SEED=+process.argv[4]||Date.now()%1e9|0;
const LAPSE=process.env.LAPSE!=null?+process.env.LAPSE:.25;// share of turns a hero loses to a mistake. Set so that parties of 3 and more win about as often as with the first bot
const seedAll=s=>{Math.random=L.Math.random=L.rng(s)};// dice for the bot and for the run seed
// What must hold after every action
function check(S,a){if(S.phase!=='play')return;const at=new Set(),m=L.mapOf(S),bad=t=>{throw new Error(`${t} after ${JSON.stringify(a)} on floor ${S.floor}, seed ${S.seed}`)};
  for(const u of[...S.heroes.filter(h=>!h.down),...S.foes]){const k=I(u.x,u.y);if(at.has(k))bad('two living units on hex '+u.x+','+u.y);at.add(k);if(!m.t[k])bad('a unit inside a wall');if(!(u.hp>0))bad('a living unit without health')}
  for(const h of S.heroes)if(h.down&&(h.hp!==0||!m.t[I(h.x,h.y)]))bad('a broken fallen hero');if(S.mode==='explore'&&S.heroes.some(h=>h.down))bad('a fallen hero outside combat');if(S.heroes.every(h=>h.down))bad('the run goes on with nobody standing');if(S.mode==='combat'&&!S.foes.some(f=>f.awake))bad('a fight without foes')}
function bot(S,uid){const mine=S.heroes.filter(h=>h.owner===uid&&!h.down);
  if(S.mode==='explore'){for(const h of mine)if(h.pick.length)return{t:'pick',h:h.id,id:h.pick[Math.floor(Math.random()*h.pick.length)]};
    for(const h of mine)for(const it of S.bag)if(L.canUse(h,it)&&L.worth(it)>L.worth(h.eq[it.slot]))return{t:'equip',h:h.id,id:it.id};
    for(const h of mine){const st=S.loot.find(l=>l.k==='stairs');if(st&&h.x===st.x&&h.y===st.y){S._em=0;return{t:'descend',h:h.id}}}
    const h=mine[Math.floor(Math.random()*mine.length)];if(!h)return null;const P=L.paths(S,h),m=L.mapOf(S),goals=[];
    S.loot.filter(l=>!l.used&&l.k!=='stairs').forEach(l=>goals.push(I(l.x,l.y)));
    for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&!S.traps.includes(i)&&L.canEnd(S,i%W,(i/W)|0,h)&&L.seenFrom(m,i%W,(i/W)|0,L.SIGHT).some(k=>m.t[k]&&S.seen[k]!=='1'))goals.push(i);// only hexes that really show something new, or the walk never ends
    const st=S.loot.find(l=>l.k==='stairs');let g=goals.filter(i=>P.d[i]>0);S._em=(S._em||0)+1;if(S._em>150&&st&&P.d[I(st.x,st.y)]>0)g=[I(st.x,st.y)];
    if(!g.length&&st&&S.seen[I(st.x,st.y)]==='1')g=[I(st.x,st.y)];let best=-1,bd=1e9;for(const i of g)if(P.d[i]>0&&P.d[i]<bd&&L.canEnd(S,i%W,(i/W)|0,h)){bd=P.d[i];best=i}
    return best<0?null:{t:'move',h:h.id,x:best%W,y:(best/W)|0}}
  if(S.ready[uid])return null;
  for(const h of mine){if(L.rng(S.seed+S.floor*7919+S.round*104729+S.heroes.indexOf(h)*31)()<LAPSE)continue;const sks=[...L.CL[h.cls].sk,'revive'].filter(id=>L.skillOk(S,h,id)).sort(()=>Math.random()-.5);
    for(const id of sks){const sk=L.skOf(h,id);
      if(sk.tg==='self'){if(id==='prayer'&&!S.heroes.some(a=>a.hp<a.mhp*.7))continue;if(sk.aoe&&!sk.ally&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=sk.aoe))continue;if(sk.taunt&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=3))continue;return{t:'skill',h:h.id,s:id,x:h.x,y:h.y}}
      const cs=L.cellsWithin(h.x,h.y,L.skRange(h,sk)).filter(([x,y])=>L.validTarget(S,h,id,x,y));let c=null;
      if(sk.tg==='foe')c=cs.sort((a,b)=>L.foeAt(S,a[0],a[1]).hp-L.foeAt(S,b[0],b[1]).hp)[0];
      else if(sk.tg==='ally')c=cs.filter(([x,y])=>{const a=L.mendAt(S,x,y);return a.hp<a.mhp-5})[0];
      else if(sk.tg==='down')c=cs.find(([x,y])=>!S.foes.some(f=>f.awake&&L.hd(f.x,f.y,x,y)<=1));else if(!sk.tp)c=cs.find(([x,y])=>S.foes.filter(f=>L.hd(f.x,f.y,x,y)<=(sk.aoe||0)).length>=2)||cs.find(([x,y])=>L.foeAt(S,x,y));
      if(c)return{t:'skill',h:h.id,s:id,x:c[0],y:c[1]}}
    // Stand where the basic attack reaches a foe, as far off as it allows. Otherwise walk towards the nearest foe, around the rock and not through it
    if(h.mp>0){const P=L.paths(S,h),m=L.mapOf(S),foes=S.foes.filter(f=>f.awake),want=L.skRange(h,L.skOf(h,L.CL[h.cls].sk[0])),way=L.field(S,foes.map(f=>I(f.x,f.y)),new Set(S.traps));
      const rate=i=>{const x=i%W,y=(i/W)|0,ds=foes.map(f=>L.hd(f.x,f.y,x,y)),hit=foes.some((f,k)=>ds[k]<=want&&(ds[k]<=1||L.sees(m,x,y,f.x,f.y)));return hit?want-Math.min(...ds):100+way[i]};
      let best=-1,bs=rate(I(h.x,h.y));for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&!S.traps.includes(i)&&L.canEnd(S,i%W,(i/W)|0,h)){const s=rate(i);if(s<bs){bs=s;best=i}}
      if(best>=0)return{t:'move',h:h.id,x:best%W,y:(best/W)|0}}}
  return{t:'end'}}
function run(n,players,k){const S=L.newState('t','p0'),uids=Array.from({length:players},(_,i)=>'p'+i);
  for(let i=0;i<n;i++)L.apply(S,uids[i%players],{t:'add',cls:CLS[(i+k)%6],name:'H'+i});
  if(!L.apply(S,'p0',{t:'start'}))throw new Error('start failed');
  let steps=0,stuck=0,rounds=0;
  while(S.phase==='play'&&steps<4000){steps++;let did=false;
    for(const u of uids){const a=bot(S,u);if(a&&L.apply(S,u,a)){did=true;check(S,a)}}
    if(S.mode==='combat')rounds=S.round;if(rounds>300)return{phase:'stalled-combat',floor:S.floor};
    if(!did){if(S.mode==='combat')for(const u of uids)if(S.ready[u]){L.apply(S,u,{t:'force'});break}if(++stuck>40)break}else stuck=0}
  return{phase:S.phase,floor:S.floor,finds:S.bag.length+S.heroes.reduce((a,h)=>a+L.SLOTS.filter(s=>h.eq[s]).length,0)}}
const res={},solo={};let stalled=0;
for(const n of SIZES){const r={won:0,lost:0,unfinished:0,stalledCombat:0,itemsPerHero:0};for(let k=0;k<N;k++){seedAll(SEED+n*1e5+k);let o;try{o=run(n,Math.min(n,3),k)}catch(e){console.error(`FAIL: ${n} heroes, run ${k}, seed ${SEED}`);throw e}
    r.itemsPerHero+=(o.finds||0)/n/N;const end=o.phase==='won'?'won':o.phase==='lost'?'lost':o.phase==='stalled-combat'?'stalledCombat':'unfinished';r[end]++;
    if(process.env.V&&end!=='won'&&end!=='lost')console.log(n,k,end,'floor',o.floor);
    if(n===1){const c=CLS[k%6],q=solo[c]||(solo[c]={won:0,runs:0});q.runs++;if(end==='won')q.won++}}r.itemsPerHero=+r.itemsPerHero.toFixed(1);res[n+' heroes']=r;stalled+=r.unfinished+r.stalledCombat}
console.table(res);
if(Object.keys(solo).length)console.log('one hero, won by class: '+Object.keys(solo).map(c=>`${c} ${solo[c].won}/${solo[c].runs}`).join(', '));
console.log('seed '+SEED);
// Every run should end in a win or a loss. Measured on 2026-12-15 at 150 runs per size: 0 of 900 never ended (9 of 900 on the rules before that day, with this same bot)
const runs=N*SIZES.length,limit=Math.max(2,Math.floor(runs*.02));
if(stalled>limit){console.error(`FAIL: ${stalled} of ${runs} runs never ended (at most ${limit} may)`);process.exit(1)}
// A loose band: catches foes that never act, or hit far too hard. Usual value is about 65%
const won=Object.values(res).reduce((a,r)=>a+r.won,0)/runs;if(runs>=60&&SIZES.length===6&&(won<.35||won>.92)){console.error(`FAIL: ${Math.round(won*100)}% of runs won, expected 35 to 92%`);process.exit(1)}
if(stalled)console.warn(`note: ${stalled} of ${runs} runs never ended (at most ${limit} may). Run again with V=1 and the seed to see which`);
console.log('PASS: no exceptions, no shared hexes, runs that never end within limit');

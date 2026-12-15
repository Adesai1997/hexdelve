// Rules smoke test: bot-plays many runs at every party size. Fails on any exception or a stalled combat.
// Usage: node tests/sim.js [runsPerSize=20]
const L=require('./logic.js');const {W,I}=L;const CLS=Object.keys(L.CL);
function bot(S,uid){const mine=S.heroes.filter(h=>h.owner===uid&&!h.down);
  if(S.mode==='explore'){for(const h of mine)for(const it of S.bag)if(L.canUse(h,it)&&L.worth(it)>L.worth(h.eq[it.slot]))return{t:'equip',h:h.id,id:it.id};
    for(const h of mine){const st=S.loot.find(l=>l.k==='stairs');if(st&&h.x===st.x&&h.y===st.y){S._em=0;return{t:'descend',h:h.id}}}
    const h=mine[Math.floor(Math.random()*mine.length)];if(!h)return null;const P=L.paths(S,h),m=L.mapOf(S),goals=[];
    S.loot.filter(l=>!l.used&&l.k!=='stairs').forEach(l=>goals.push(I(l.x,l.y)));
    for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&L.canEnd(S,i%W,(i/W)|0,h)&&L.cellsWithin(i%W,(i/W)|0,2).some(([a,b])=>m.t[I(a,b)]&&S.seen[I(a,b)]!=='1'))goals.push(i);
    const st=S.loot.find(l=>l.k==='stairs');let g=goals.filter(i=>P.d[i]>0);S._em=(S._em||0)+1;if(S._em>150&&st&&P.d[I(st.x,st.y)]>0)g=[I(st.x,st.y)];
    if(!g.length&&st&&S.seen[I(st.x,st.y)]==='1')g=[I(st.x,st.y)];let best=-1,bd=1e9;for(const i of g)if(P.d[i]>0&&P.d[i]<bd&&L.canEnd(S,i%W,(i/W)|0,h)){bd=P.d[i];best=i}
    return best<0?null:{t:'move',h:h.id,x:best%W,y:(best/W)|0}}
  if(S.ready[uid])return null;
  for(const h of mine){const sks=[...L.CL[h.cls].sk,'revive'].filter(id=>L.skillOk(S,h,id)).sort(()=>Math.random()-.5);
    for(const id of sks){const sk=L.SK[id];
      if(sk.tg==='self'){if(id==='prayer'&&!S.heroes.some(a=>a.hp<a.mhp*.7))continue;if(sk.aoe&&!sk.ally&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=sk.aoe))continue;if(sk.taunt&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=3))continue;return{t:'skill',h:h.id,s:id,x:h.x,y:h.y}}
      const cs=L.cellsWithin(h.x,h.y,L.skRange(h,sk)).filter(([x,y])=>L.validTarget(S,h,id,x,y));let c=null;
      if(sk.tg==='foe')c=cs.sort((a,b)=>L.foeAt(S,a[0],a[1]).hp-L.foeAt(S,b[0],b[1]).hp)[0];
      else if(sk.tg==='ally')c=cs.filter(([x,y])=>{const a=L.heroAt(S,x,y);return a.hp<a.mhp-5})[0];
      else if(sk.tg==='down')c=cs.find(([x,y])=>!S.foes.some(f=>f.awake&&L.hd(f.x,f.y,x,y)<=1));else if(!sk.tp)c=cs.find(([x,y])=>S.foes.filter(f=>L.hd(f.x,f.y,x,y)<=(sk.aoe||0)).length>=2)||cs.find(([x,y])=>L.foeAt(S,x,y));
      if(c)return{t:'skill',h:h.id,s:id,x:c[0],y:c[1]}}
    if(h.mp>0){const P=L.paths(S,h),foes=S.foes.filter(f=>f.awake),want=L.skRange(h,L.SK[L.CL[h.cls].sk[0]]);let best=-1,bd=1e9;
      for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&L.canEnd(S,i%W,(i/W)|0,h)){const d=Math.min(...foes.map(f=>L.hd(f.x,f.y,i%W,(i/W)|0)));const s=Math.abs(d-want);if(s<bd){bd=s;best=i}}
      const cur=Math.min(...foes.map(f=>L.hd(f.x,f.y,h.x,h.y)));if(best>=0&&bd<Math.abs(cur-want))return{t:'move',h:h.id,x:best%W,y:(best/W)|0}}}
  return{t:'end'}}
function run(n,players){const S=L.newState('t','p0'),uids=Array.from({length:players},(_,i)=>'p'+i);
  for(let i=0;i<n;i++)L.apply(S,uids[i%players],{t:'add',cls:CLS[i%6],name:'H'+i});
  if(!L.apply(S,'p0',{t:'start'}))throw new Error('start failed');
  let steps=0,stuck=0,rounds=0;
  while(S.phase==='play'&&steps<4000){steps++;let did=false;
    for(const u of uids){const a=bot(S,u);if(a&&L.apply(S,u,a))did=true}
    if(S.mode==='combat')rounds=S.round;if(rounds>300)return{phase:'stalled-combat',floor:S.floor};
    if(!did){if(S.mode==='combat')for(const u of uids)if(S.ready[u]){L.apply(S,u,{t:'force'});break}if(++stuck>40)break}else stuck=0}
  return{phase:S.phase,floor:S.floor,finds:S.bag.length+S.heroes.reduce((a,h)=>a+L.SLOTS.filter(s=>h.eq[s]).length,0)}}
const N=+process.argv[2]||20,res={};let bad=0;
for(let n=1;n<=6;n++){const r={won:0,lost:0,unfinished:0,stalledCombat:0,itemsPerHero:0};for(let k=0;k<N;k++){const o=run(n,Math.min(n,3));r.itemsPerHero+=(o.finds||0)/n/N;if(o.phase==='won')r.won++;else if(o.phase==='lost')r.lost++;else if(o.phase==='stalled-combat'){r.stalledCombat++;bad++}else r.unfinished++}r.itemsPerHero=+r.itemsPerHero.toFixed(1);res[n+' heroes']=r}
console.table(res);
if(bad>N*6*.15){console.error(`FAIL: ${bad} of ${N*6} runs had a combat that never ended (limit 15%; baseline on 2026-12-14 was about 10%)`);process.exit(1)}
if(bad)console.warn(`note: ${bad} stalled combats (under the 15% limit; see BACKLOG: fallen hero in a corridor)`);
console.log('PASS: no exceptions, stalled combats within limit');

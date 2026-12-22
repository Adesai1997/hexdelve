// Stages fights with a poisoned foe out of sight (A), a sleeping poisoned foe in sight during a fight (B, B2) and between fights (C). Rules only.
// poison.py runs it once for every page it meets. Usage: node stage.js > staged.json
const load=require('../load.js'),L=load();const {seedAll,play}=load.bot(L);
const clone=o=>JSON.parse(JSON.stringify(o)),STOP={},W=L.W,H=L.H,I=L.I,out={};
for(let seed=5;seed<200&&!out.A;seed++){seedAll(seed);const S=L.newState('solo','solo');S.solo=true;L.apply(S,'solo',{t:'add',cls:'rogue',name:''});L.apply(S,'solo',{t:'add',cls:'knight',name:''});L.apply(S,'solo',{t:'start'});let st=null;
  try{play(S,['solo'],4000,T=>{if(T.phase==='play'&&T.mode==='combat'&&T.round===1&&T.foes.filter(f=>f.awake).length>=2&&T.heroes.every(h=>!h.down)){st=clone(T);throw STOP}})}catch(e){if(e!==STOP)throw e}
  if(!st)continue;const m=L.mapOf(st),aw=st.foes.filter(f=>f.awake),X=aw[0],N=aw[1];
  // a spot more than 14 steps from every foe of the group and out of their sight, with two free hexes
  const way=L.field(st,aw.map(f=>I(f.x,f.y)),new Set(st.traps));let spot=-1;
  for(let i=0;i<W*H;i++){const x=i%W,y=(i/W)|0;if(!m.t[i]||way[i]<15||st.traps.includes(i)||L.foeAt(st,x,y)||st.loot.some(l=>l.x===x&&l.y===y))continue;if(aw.some(f=>L.sees(m,x,y,f.x,f.y)&&L.hd(x,y,f.x,f.y)<=8))continue;spot=i;break}
  if(spot<0)continue;const sx=spot%W,sy=(spot/W)|0,nbs=L.cellsWithin(sx,sy,1).filter(([x,y])=>(x!==sx||y!==sy)&&m.t[I(x,y)]&&!L.foeAt(st,x,y)&&!st.traps.includes(I(x,y))&&!st.loot.some(l=>l.x===x&&l.y===y));if(nbs.length<2)continue;
  const A=clone(st);A.seen='1'.repeat(W*H);A.heroes[0].x=sx;A.heroes[0].y=sy;A.heroes[1].x=nbs[0][0];A.heroes[1].y=nbs[0][1];
  const fx=A.foes.find(f=>f.id===X.id),fn=A.foes.find(f=>f.id===N.id);fx.st={poison:3,pd:2};fx.hp=Math.min(fx.hp,5);fn.x=nbs[1][0];fn.y=nbs[1][1];fn.g=Math.max(...A.foes.map(f=>f.g))+1;fn.hp=fn.mhp=60;
  // every other foe of the first group stays where it is; sleepers of other groups near the spot would wake, so they go
  A.foes=A.foes.filter(f=>f.awake||way[I(f.x,f.y)]>=0&&L.hd(f.x,f.y,sx,sy)>9);A.fx=[];
  if(!L.okState(A)||!L.loadState(clone(A))){process.stderr.write('A refused '+seed+'\n');continue}
  if(L.vis(A).has(I(fx.x,fx.y)))continue;
  out.A={S:A,x:fx.id,near:fn.id,seed};
  // B: the same fight, the poisoned foe asleep and three hexes from the rogue in plain sight
  const B=clone(A),bx=B.foes.find(f=>f.id===X.id);let put=null;for(const [x,y] of L.cellsWithin(sx,sy,4)){const i=I(x,y);if(m.t[i]&&L.hd(x,y,sx,sy)>=2&&!L.occupied(B,x,y)&&!B.traps.includes(i)&&L.sees(m,sx,sy,x,y)&&!B.loot.some(l=>l.x===x&&l.y===y)){put=[x,y];break}}
  if(put){bx.x=put[0];bx.y=put[1];bx.awake=false;bx.g=Math.max(...B.foes.map(f=>f.g))+1;bx.hp=bx.mhp;B.foes=B.foes.filter(f=>f===bx||f.id===N.id);if(L.okState(B)&&L.loadState(clone(B))){out.B={S:B,x:bx.id};
    const B2=clone(B);B2.foes.find(f=>f.id===X.id).hp=2;out.B2={S:B2,x:bx.id};
    const C=clone(B);C.foes=C.foes.filter(f=>f.id===X.id);C.mode='explore';C.round=0;C.ready={};C.heroes.forEach(h=>{h.cd={};h.st={}});if(L.okState(C)&&L.loadState(clone(C)))out.C={S:C,x:bx.id}}}
  process.stderr.write(`seed ${seed} staged ${Object.keys(out)} X ${fx.kind} at ${fx.x},${fx.y} heroes at ${sx},${sy}\n`)}
console.log(JSON.stringify(out));

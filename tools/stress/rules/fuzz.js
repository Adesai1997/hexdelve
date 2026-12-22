// Random hand-made fights on real floors: awake and sleeping foes in several groups, effects on any of them, elites, the boss, 1 to 6 heroes, runes.
// Usage: node fuzz.js <firstSeed> <count>   ONLY=<seed> replays one and prints the failure in full. Every scenario is made from its seed alone.
// SECS=<n> stops after n seconds. FAST=1 leaves out the replay on a copy and the card looks. STOPSTALL=<n> stops after n fights that never end; STALLONLY=1 prints only those
const {L,H_,stats,inv,fail,Bad,clone,fxOn,load}=require('./harness.js'),{W,H,I}=L;
const B=load.bot(L);
const KINDS=Object.keys(L.FO).filter(k=>!L.FO[k].boss),ELS=Object.keys(L.EL),CLS=Object.keys(L.CL);
function scene(s){const R=L.rng(s*7+1),pick=a=>a[Math.floor(R()*a.length)],n=1+Math.floor(R()*6),players=1+Math.floor(R()*Math.min(n,3)),uids=Array.from({length:players},(_,i)=>'p'+i);
  L.Math.random=L.rng(s);let S=L.newState('t','p0');for(let i=0;i<n;i++)L.apply(S,uids[i%players],{t:'add',cls:pick(CLS),name:'H'+i});if(!L.apply(S,'p0',{t:'start'}))throw new Error('start');
  S.seed=S.lseed=S.useed=1000+s;S.floor=1+Math.floor(R()*3);L.populate(S);S.log=[];S.fx=[];
  const m=L.mapOf(S),free=new Set(),o=pick(m.rooms),floorOf=(c,r)=>L.cellsWithin(c.x,c.y,r).filter(([x,y])=>m.t[I(x,y)]&&!free.has(I(x,y))),near=floorOf(o,3+Math.floor(R()*4)),
    take=l=>{if(!l.length)return null;const c=l.splice(Math.floor(R()*l.length),1)[0];if(free.has(I(c[0],c[1])))return take(l);free.add(I(c[0],c[1]));return c};
  S.heroes.forEach((h,i)=>{const c=take(near);h.id='h'+i;h.x=c[0];h.y=c[1];h.lvl=1+Math.floor(R()*3);
    const ups=Object.keys(L.UP).filter(u=>L.upHas(h,u));for(let k=1;k<h.lvl;k++){const u=pick(ups);if(L.UP[u].cls&&h.up.includes(u))continue;h.up.push(u);const st=L.UP[u].st||{};for(const q of L.FLAT)h[q]+=st[q]||0}h.lvl=Math.max(h.lvl,h.up.length+1);
    if(R()<.4)h.eq.trinket={id:'t'+i,slot:'trinket',base:'Ring',rar:1,ilvl:1,n:'Ring',af:[],st:pick([{crit:20},{leech:20},{crit:30,leech:10},{cdr:1},{crit:30}])};
    if(R()<.3)h.eq.weapon={id:'w'+i,slot:'weapon',w:Object.keys(L.WF).find(w=>L.WF[w].cls.includes(h.cls)),base:'Blade',rar:1,ilvl:1,n:'Blade',af:[],st:pick([{poison:1},{poison:3},{leech:15},{rng:1},{crit:25,poison:2}])};
    h.arm+=Math.floor(R()*3);h.hp=R()<.3?1+Math.floor(R()*3):1+Math.floor(R()*h.mhp);h.ap=L.apMax(n);h.mp=h.mv;h.cd={};h.st={};
    if(R()<.15){h.st.poison=1+Math.floor(R()*3);h.st.pd=1+Math.floor(R()*4)}if(R()<.1){h.st.burn=1+Math.floor(R()*2);h.st.bd=2}if(R()<.15){h.st.guard=1;h.st.taunt=1}});
  S.heroes.forEach((h,i)=>{if(i&&R()<.15)Object.assign(h,{down:true,hp:0,ap:0,mp:0,st:{}})});
  // groups: 1 awake beside the party, 2 asleep nearby, 3 asleep in another room, 4 awake in another room (rests if far), 5 asleep in a third room
  const rooms=m.rooms.filter(r=>r!==o).sort(()=>R()-.5),foes=[];let boss=false;
  const mk=(c,g,awake)=>{if(!c)return;let kind=pick(KINDS),el;if(!boss&&R()<.06){kind='warden';boss=true}else if(R()<.4)el=pick(ELS);const st={};for(const k of['stun','root','poison','vuln'])if(R()<.25)st[k]=1+Math.floor(R()*3);if(st.poison)st.pd=1+Math.floor(R()*5);
    const mhp=kind==='warden'?40:30,hp=R()<.3?1+Math.floor(R()*4):1+Math.floor(R()*25);foes.push({id:'',kind,x:c[0],y:c[1],hp,mhp,dmg:1+Math.floor(R()*8),arm:Math.floor(R()*3)+(el==='armored'?2:0),awake,g,st,...(el?{el}:{})})};
  for(let k=1+Math.floor(R()*5);k--;)mk(take(near),1,R()<.92);
  const mid=floorOf(o,9);for(let k=Math.floor(R()*4);k--;)mk(take(mid),2,false);
  [[3,false,3],[4,true,3],[5,false,2]].forEach(([g,aw,mx],i)=>{const r=rooms[i];if(!r)return;const cs=floorOf(r,r.r+1);for(let k=Math.floor(R()*(mx+1));k--;)mk(take(cs),g,aw)});
  foes.sort(()=>R()-.5);foes.forEach((f,i)=>f.id='f'+i);if(!foes.some(f=>f.awake))foes[0].awake=true;S.foes=foes;
  const spare=floorOf(o,6);for(let k=Math.floor(R()*5);k--;){const c=take(spare);if(c&&!S.traps.includes(I(c[0],c[1])))S.traps.push(I(c[0],c[1]))}
  S.mode='combat';S.round=1+Math.floor(R()*30);S.ready={};S.fc=1;S.seen='0'.repeat(W*H);L.reveal(S);
  const T=L.loadState(S);if(!T)throw new Error('the made state does not load');return{S:T,uids,R,n}}
const RK={n:0,diffSame:0,diffSkip:0,diffKinds:{}};
// One poisoned foe about to die, once asleep and once awake, in a group of its own: the round must come out the same
function twin(S0,R){const T=clone(S0),i=Math.floor(R()*T.foes.length),X=T.foes[i];X.g=99;X.st.poison=1+Math.floor(R()*3);X.st.pd=X.hp+Math.floor(R()*3);X.mhp=X.hp;const out=[];
  for(const aw of[false,true]){const A=clone(T);A.foes[i].awake=aw;L.Math.random=L.rng(77);H_.check=true;L.ctx.enemyPhase(A);const ev=H_.last.ev,k=ev.findIndex(e=>e.t==='slain'&&e.id===X.id);out.push({A,clean:k>=0&&ev[k].how==='succumbs to poison'&&!ev.slice(0,k).some(e=>e.t==='burst')})}
  RK.n++;if(!out[0].clean||!out[1].clean){RK.diffSkip++;return}
  const key=`${X.kind}${X.el?'/'+X.el:''}`;if(JSON.stringify(out[0].A)===JSON.stringify(out[1].A)){RK.diffSame++;RK.diffKinds[X.el||(L.FO[X.kind].boss?'boss':'plain')]=(RK.diffKinds[X.el||(L.FO[X.kind].boss?'boss':'plain')]||0)+1;return}
  const a=out[0].A,b=out[1].A,d=Object.keys(a).filter(k=>JSON.stringify(a[k])!==JSON.stringify(b[k]));fail(`a sleeper's poison death differs from an awake foe's (${key}, foe ${X.id}) in: ${d.join(', ')}`)}
function rnd(S,u,R){const mine=S.heroes.filter(h=>h.owner===u&&!h.down);if(!mine.length||S.mode==='combat'&&S.ready[u])return null;const h=mine[Math.floor(R()*mine.length)],r=R(),pick=a=>a[Math.floor(R()*a.length)];
  if(S.mode==='combat'&&r<.12)return{t:'end'};
  if(r<.45){const P=L.paths(S,h),c=[];for(let i=0;i<W*H;i++)if(P.d[i]>0&&L.canEnd(S,i%W,(i/W)|0,h))c.push(i);if(c.length){const i=pick(c);return{t:'move',h:h.id,x:i%W,y:(i/W)|0}}}
  if(S.mode==='combat'){const sks=[...L.CL[h.cls].sk,'revive'].filter(id=>L.skillOk(S,h,id));if(sks.length){const id=pick(sks),sk=L.skOf(h,id);if(sk.tg==='self')return{t:'skill',h:h.id,s:id,x:h.x,y:h.y};
      const cs=L.cellsWithin(h.x,h.y,L.skRange(h,sk)).filter(([x,y])=>L.validTarget(S,h,id,x,y));if(cs.length){const pf=cs.filter(([x,y])=>S.foes.some(f=>L.hd(f.x,f.y,x,y)<=(sk.aoe||0))),c=pick(pf.length&&R()<.8?pf:cs);return{t:'skill',h:h.id,s:id,x:c[0],y:c[1]}}}return{t:'end'}}
  return null}
const out={scenes:0,actions:0,stalled:0,ended:{},fights:0,shadowJSON:0,shadowLoad:0,cardLooks:0,drainChecks:0,fail:{}};
function run(s){const {S,uids,R}=scene(s),mode=s%3,mixed=R()<.35;let sh=mode&&!process.env.FAST?{S:clone(S)}:null,step=0,idle=0,expl=0,rounds0=stats.rounds;const fc0=S.fc;out.scenes++;
  Math.random=L.rng(s+5);inv(S);twin(S,R);
  const doIt=(u,a)=>{step++;L.Math.random=L.rng(s*1000+step);H_.check=true;
    // Drain and lifesteal: the healer gains no more than half (or the share) of the health the foes really lost
    const h=a.t==='skill'&&S.heroes.find(x=>x.id===a.h),hp0=h?h.hp:0,f0=a.t==='skill'?S.foes.reduce((n,f)=>n+f.hp,0):0,b4=h&&a.s==='drain'?clone(S):null;
    const ok=L.apply(S,u,a);if(ok){out.actions++;inv(S);
      if(b4&&S.phase==='play'&&S.mode==='combat'&&S.fc===b4.fc&&S.round===b4.round&&!h.down){const t=L.foeAt(b4,a.x,a.y),lost=t?t.hp-((S.foes.find(f=>f.id===t.id)||{hp:0}).hp):0,cap=Math.ceil(Math.min(lost,t?t.hp:0)/2)+Math.floor(Math.min(lost,t?t.hp:0)*L.gear(h,'leech')/100+1);out.drainChecks++;if(h.hp-hp0>cap)fail(`Drain healed ${h.hp-hp0} from ${lost} health taken`);if(t&&!L.gear(h,'leech')&&t.el!=='explosive'&&h.hp-hp0!==Math.min(h.mhp-hp0,Math.ceil(lost/2)))fail(`Drain healed ${h.hp-hp0}, expected ${Math.min(h.mhp-hp0,Math.ceil(lost/2))} from ${lost} taken`)}}
    if(sh){L.Math.random=L.rng(s*1000+step);H_.check=false;sh.S=mode===1?clone(sh.S):L.loadState(sh.S);if(!sh.S)fail('a state from play does not load');const ok2=L.apply(sh.S,u,a);H_.check=true;if(ok)out[mode===1?'shadowJSON':'shadowLoad']++;
      if(ok!==ok2||JSON.stringify(S)!==JSON.stringify(sh.S)){const d=Object.keys(S).filter(k=>JSON.stringify(S[k])!==JSON.stringify(sh.S[k]));fail(`replay on a ${mode===1?'JSON copy':'loaded copy'} differs after ${JSON.stringify(a)} in: ${d.join(', ')}`)}}
    if(ok&&S.phase==='play'&&S.mode==='combat'&&R()<.15&&!process.env.FAST){const b=JSON.stringify(S);const mr=L.Math.random;L.Math.random=L.rng(2);for(const f of S.foes){const t=L.intentTxt(S,f);L.threat(S,f);L.effects(f);if(/undefined|NaN|null/.test(t))fail('card text: '+t)}L.Math.random=mr;out.cardLooks++;if(JSON.stringify(S)!==b)fail('looking at the cards changed the state')}
    return ok};
  while(S.phase==='play'&&step<900){let did=false;
    for(const u of uids){if(S.phase!=='play')break;const a=(mixed&&R()<.4?rnd(S,u,R):null)||B.bot(S,u);if(a&&doIt(u,a))did=true}
    if(S.phase!=='play')break;if(stats.rounds-rounds0>300){out.stalled++;(out.stallSeeds=out.stallSeeds||[]).push({s,mixed,round:S.round,fc:S.fc,heroes:S.heroes.map(h=>`${h.cls} ${h.hp}/${h.mhp} arm${h.arm} pow${h.pow}${h.down?' down':''}`),awake:S.foes.filter(f=>f.awake).map(f=>`${f.kind}${f.el?'/'+f.el:''} ${f.hp}/${f.mhp} dmg${f.dmg} arm${f.arm} ${JSON.stringify(f.st)} seen${S.seen[I(f.x,f.y)]}`),asleep:S.foes.filter(f=>!f.awake).length,floor:S.floor,runes:S.traps.length,runeDmg:L.runeDmg(S),wayWithoutRunes:S.foes.filter(f=>f.awake).map(f=>L.field(S,L.live(S).map(h=>I(h.x,h.y)),new Set(S.traps))[I(f.x,f.y)]),wayOverRunes:S.foes.filter(f=>f.awake).map(f=>L.field(S,L.live(S).map(h=>I(h.x,h.y)))[I(f.x,f.y)])});if(process.env.STOPSTALL)process.exitCode=3;return'stalled'}
    if(S.mode==='explore'){if(++expl>25||S.fc>fc0+2)break}
    if(!did){if(S.mode==='combat')for(const u of uids)if(S.ready[u]){doIt(u,{t:'force'});break}if(++idle>40)break}else idle=0}
  out.fights+=S.fc-fc0+1;const e=S.phase!=='play'?S.phase:S.mode==='combat'?'fight still on':'explore';out.ended[e]=(out.ended[e]||0)+1;return e}
const A=+process.argv[2]||1,N=+process.argv[3]||200,ONLY=+process.env.ONLY||0,t0=Date.now();
let lastSeed=0;const SECS=+process.env.SECS||1e9;for(let s=ONLY||A;s<(ONLY?ONLY+1:A+N)&&(Date.now()-t0)/1000<SECS&&!(process.env.STOPSTALL&&out.stalled>=+process.env.STOPSTALL);s++){lastSeed=s;try{run(s)}catch(e){const k=(e instanceof Bad?'':'EXCEPTION ')+String(e.message).replace(/[0-9]+/g,'#').slice(0,90);(out.fail[k]=out.fail[k]||[]).push(s);if(ONLY){console.log(e.stack)}}H_.rec=null;H_.check=true}
if(process.env.STALLONLY){console.log(JSON.stringify({seeds:[A,lastSeed],stalls:out.stallSeeds,fail:out.fail}));process.exit(0)}for(const k in out.fail)out.fail[k]=out.fail[k].length+' scenes, e.g. seeds '+out.fail[k].slice(0,6).join(',');
console.log(JSON.stringify({seeds:[A,lastSeed],secs:(Date.now()-t0)/1000|0,out,twin:RK,stats},null,1));

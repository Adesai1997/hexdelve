// Whole bot runs on the current page: every enemy round checked by harness.js, invariants after every action. With an old revision as the last argument the same seeds
// are played on those rules too (plain), and sum.js makes the table of the pairs.
// Usage: [SECS=230] node runs.js <heroes> <firstRun> <lastRun> [old git revision or file]   Appends one JSON line a run to out/runs_<heroes>.jsonl; seeds as in tests/sim.js with SEED 20261221
const fs=require('fs'),{L,H_,stats,inv,Bad,fxOn,load}=require('./harness.js');
const n=+process.argv[2],A=+process.argv[3]||0,Z=process.argv[4]!=null?+process.argv[4]:149,OLD=process.argv[5]&&process.argv[5]!=='new'?process.argv[5]:null,SEED=20261221,SECS=+process.env.SECS||1e9,t0=Date.now();
if(!(n>=1&&n<=6)){console.error('Usage: node runs.js <heroes 1-6> <firstRun> <lastRun> [old git revision or file]');process.exit(2)}
const extra={fightsBegun:0,fightsBegunWithAilingFoes:0,foesCarryingEffectsIntoAFight:0,fightsEndedWithAilingSleepers:0,sleepersLeftAiling:0,sleepersLeftWithPoisonThatWouldKill:0};
// deaths: falls in the run itself. The foe cards play rounds on copies of the state, and a fall there does not count
function mk(Lx,heavy){const c={rounds:0,deaths:0,real:null};Lx.wrap('enemyPhase',o=>function(S){c.rounds++;return o(S)});Lx.wrap('hurt',o=>function(S,h,d){const was=h.down;const r=o(S,h,d);if(h.down&&!was&&S===c.real)c.deaths++;return r});
  if(heavy){Lx.wrap('startCombat',o=>function(S){const k=S.foes.filter(f=>f.hp>0&&fxOn(f.st)).length;extra.fightsBegun++;if(k){extra.fightsBegunWithAilingFoes++;extra.foesCarryingEffectsIntoAFight+=k}return o(S)});
    Lx.wrap('endCombat',o=>function(S){const a=S.foes.filter(f=>f.hp>0&&fxOn(f.st));if(a.length){extra.fightsEndedWithAilingSleepers++;extra.sleepersLeftAiling+=a.length;extra.sleepersLeftWithPoisonThatWouldKill+=a.filter(f=>f.st.poison>0&&f.hp<=f.st.pd*f.st.poison).length}return o(S)})}
  const B=load.bot(Lx),CLS=Object.keys(Lx.CL);
  return(k)=>{c.rounds=c.deaths=0;B.seedAll(SEED+n*1e5+k);const players=Math.min(n,3),S=Lx.newState('t','p0'),uids=Array.from({length:players},(_,i)=>'p'+i);for(let i=0;i<n;i++)Lx.apply(S,uids[i%players],{t:'add',cls:CLS[(i+k)%6],name:'H'+i});Lx.apply(S,'p0',{t:'start'});c.real=S;
    let acts=0;const r=B.play(S,uids,4000,heavy?(S,a)=>{acts++;B.check(S,a);if(S.phase==='play')inv(S)}:B.check);return{end:r==='stalled'?'stalled':S.phase==='play'?'unfinished':S.phase,floor:S.floor,rounds:c.rounds,deaths:c.deaths,...(heavy?{acts}:{})}}}
const old=OLD?mk(load(OLD),false):null,neu=mk(L,true),fails=[],FILE=load.out(__dirname,`runs_${n}.jsonl`);let done=0,acts=0;
for(let k=A;k<=Z&&(Date.now()-t0)/1000<SECS;k++){const row={k};if(old)row.old=old(k);try{row.new=neu(k);acts+=row.new.acts}catch(e){row.err=String(e.message).slice(0,400);fails.push({k,seed:SEED+n*1e5+k,err:row.err,bad:e instanceof Bad});H_.rec=null;H_.check=true}
  fs.appendFileSync(FILE,JSON.stringify(row)+'\n');done++}
console.log(JSON.stringify({heroes:n,runs:[A,A+done-1],old:OLD||'none',secs:(Date.now()-t0)/1000|0,actionsChecked:acts,fails,extra,stats}));

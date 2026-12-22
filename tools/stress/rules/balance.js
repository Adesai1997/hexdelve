// Same bot, same seeds, plain rules: an old revision against the current page. Usage: node balance.js <runsPerSize> <sizes> <old git revision or file> [seed]
// e.g. node balance.js 150 1,2,3,4,6 70138d9   150 runs a size or more, or it says nothing about balance; about 2.5 minutes a size on one core
const load=require('../load.js');
const N=+process.argv[2]||150,SIZES=(process.argv[3]||'1,2,3,4,6').split(',').map(Number),OLD=process.argv[4],SEED=+process.argv[5]||20261221;
if(!OLD){console.error('Usage: node balance.js <runsPerSize> <sizes> <old git revision or file> [seed]');process.exit(2)}
function mk(spec){const L=load(spec),c={rounds:0,deaths:0};L.wrap('enemyPhase',o=>function(S){c.rounds++;return o(S)});L.wrap('hurt',o=>function(S,h,d){const was=h.down;const r=o(S,h,d);if(h.down&&!was)c.deaths++;return r});
  const B=load.bot(L),CLS=Object.keys(L.CL);
  return(n,k,seed)=>{c.rounds=c.deaths=0;B.seedAll(seed);const players=Math.min(n,3),S=L.newState('t','p0'),uids=Array.from({length:players},(_,i)=>'p'+i);for(let i=0;i<n;i++)L.apply(S,uids[i%players],{t:'add',cls:CLS[(i+k)%6],name:'H'+i});L.apply(S,'p0',{t:'start'});
    const r=B.play(S,uids);return{end:r==='stalled'?'stalled':S.phase,floor:S.floor,rounds:c.rounds,deaths:c.deaths}}}
const V={old:mk(OLD),new:mk()},t0=Date.now(),out={};
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length,sd=a=>{const m=mean(a);return a.length>1?Math.sqrt(a.reduce((x,y)=>x+(y-m)*(y-m),0)/(a.length-1)):0};
for(const n of SIZES){const R={old:[],new:[]};for(let k=0;k<N;k++)for(const v of['old','new'])R[v].push(V[v](n,k,SEED+n*1e5+k));
  const w=v=>R[v].map(r=>+(r.end==='won')),dw=w('new').map((x,i)=>x-w('old')[i]),dr=R.new.map((r,i)=>r.rounds-R.old[i].rounds),dd=R.new.map((r,i)=>r.deaths-R.old[i].deaths),same=R.new.filter((r,i)=>JSON.stringify(r)===JSON.stringify(R.old[i])).length;
  const row=v=>({won:(mean(w(v))*100).toFixed(1)+'%',rounds:mean(R[v].map(r=>r.rounds)).toFixed(1),deaths:mean(R[v].map(r=>r.deaths)).toFixed(2),unfinished:R[v].filter(r=>r.end!=='won'&&r.end!=='lost').length});
  out[n]={n:N,old:row('old'),new:row('new'),sameRuns:same,dWon:(mean(dw)*100).toFixed(1)+' ± '+(sd(dw)/Math.sqrt(N)*100).toFixed(1)+' pts (paired SE); unpaired SE '+(Math.sqrt(2*mean(w('old'))*(1-mean(w('old')))/N)*100).toFixed(1),dRounds:mean(dr).toFixed(2)+' ± '+(sd(dr)/Math.sqrt(N)).toFixed(2),dDeaths:mean(dd).toFixed(2)+' ± '+(sd(dd)/Math.sqrt(N)).toFixed(2)};
  console.log(n+' heroes, old '+OLD+': '+JSON.stringify(out[n])+' t='+((Date.now()-t0)/1000|0)+'s')}

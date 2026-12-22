// Makes prepared solo saves with the page's own rules and the repo's bot (read only). monkey.py runs it once for every page it meets (out/states-<key>.json). Usage: node gen.js > states.json
const load=require('../load.js'),L=load(),CLS=Object.keys(L.CL);
const {seedAll,play}=load.bot(L);
const out={fight:[],chest:[],pick:[],boss:[],nearwin:[],nearloss:[]},STOP={};
const clone=o=>JSON.parse(JSON.stringify(o));
function run(seed,n,want){seedAll(seed);const R=L.rng(seed*7+n);const S=L.newState('solo','solo');S.solo=true;
  for(let i=0;i<n;i++)L.apply(S,'solo',{t:'add',cls:CLS[Math.floor(R()*CLS.length)],name:''});L.apply(S,'solo',{t:'start'});let got=null;
  try{play(S,['solo'],4000,(T,a)=>{if(T.phase==='play'&&want(T)){got=clone(T);throw STOP}})}catch(e){if(e!==STOP)throw e}
  return got}
const boss=S=>S.foes.find(f=>L.FO[f.kind].boss);
const W={fight:S=>S.mode==='combat'&&S.round>=2,
  chest:S=>!!S.found,
  pick:S=>S.mode==='explore'&&S.heroes.some(h=>h.pick.length),
  boss:S=>S.floor===L.FLOORS&&S.mode==='combat'&&boss(S)&&boss(S).awake,
  nearwin:S=>S.floor===L.FLOORS&&S.mode==='combat'&&boss(S)&&boss(S).awake,
  nearloss:S=>S.mode==='combat'&&S.round>=2&&S.floor>=2};
let seed=100;
for(const k in W)for(const n of[1,3,6])for(let tries=0,c=0;tries<40&&c<2;tries++){const S=run(seed++,n,W[k]);if(!S)continue;
  if(k==='nearwin'){const b=boss(S);b.hp=Math.min(b.hp,3)}
  if(k==='nearloss')S.heroes.forEach(h=>{if(!h.down)h.hp=Math.min(h.hp,2)});
  if(!L.okState(S)||!L.loadState(clone(S)))throw new Error('bad prepared state '+k);
  out[k].push({n,S});c++}
console.log(JSON.stringify(out));
console.error(Object.keys(out).map(k=>k+':'+out[k].length).join(' '));

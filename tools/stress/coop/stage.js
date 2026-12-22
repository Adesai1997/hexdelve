// Plays a run with the rules bot for a number of actions and prints the state: node stage.js ann,bob,cat 7 400 [minfloor]
// stress.py --stage and away.py call it. The page: PAGE, else the repo's index.html
const load=require('../load.js'),L=load();process.env.LAPSE='0.1';const B=load.bot(L),us=(process.argv[2]||'').split(','),seed=+process.argv[3],steps=+process.argv[4],minf=+(process.argv[5]||1);
if(!us[0]||!(seed>=0)||!(steps>=0)){console.error('Usage: node stage.js ann,bob,cat <seed> <actions> [minfloor]');process.exit(2)}
for(let s=seed;s<seed+200;s++){B.seedAll(s);const S=L.newState('abcde',us[0]);us.forEach((u,i)=>L.apply(S,u,{t:'add',cls:Object.keys(L.CL)[i%Object.keys(L.CL).length],name:u[0].toUpperCase()+u.slice(1)}));L.apply(S,us[0],{t:'start'});let n=0,snap=null;
  try{B.play(S,us,6000,(T)=>{n++;if(!snap&&T.phase==='play'&&T.floor>=minf&&n>=steps)snap=JSON.stringify(T);if(snap)throw 0})}catch(e){if(e!==0)throw e}
  if(snap){console.log(snap);process.exit(0)}}
process.exit(1)

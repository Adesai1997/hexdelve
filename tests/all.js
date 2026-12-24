// Runs every suite in this folder side by side, one line each, and shows what a failing one printed. Exits non-zero if any fails.
// Usage: node tests/all.js [suite ...]   e.g. node tests/all.js rules ui_smoke.   JOBS=1 runs them one after another
const fs=require('fs'),os=require('os'),path=require('path'),{spawn}=require('child_process');
const HELPERS=['logic.js','all.js','bot.js','make_saves.js'],ARGS={'sim.js':['12']},LIMIT=15*6e4;// ms a suite may take
const WAITS=['online.py'];// sleeps nearly all the time, so it runs beside the others instead of taking the place of one
const FIRST=['rules.js','ui_smoke.py','sim.js'];// the longest first, so none of them is left to run alone at the end
const jobs=Math.max(1,+process.env.JOBS||Math.max(2,os.cpus().length)),pick=process.argv.slice(2).map(x=>path.basename(x)),name=f=>f.replace(/\.\w+$/,'');
const all=fs.readdirSync(__dirname).filter(f=>/\.(js|py)$/.test(f)&&!HELPERS.includes(f)),rank=f=>(FIRST.indexOf(f)+1)||99;
const odd=pick.filter(p=>!all.some(f=>f===p||name(f)===p));if(odd.length){console.error('No such suite: '+odd.join(', ')+'. There are: '+all.map(name).join(', '));process.exit(2)}
const queue=all.filter(f=>!pick.length||pick.includes(f)||pick.includes(name(f))).sort((a,b)=>rank(a)-rank(b)),t0=Date.now(),bad=[],secs=t=>((Date.now()-t)/1000).toFixed(0)+' s';
// Suites run in process groups of their own, so that stopping this also stops their browsers and helpers. ENGINE and HEXPAGE (ui_smoke's other browsers and other pages) never reach a gate
const kids=new Set(),stop=p=>{try{process.kill(-p.pid,'SIGKILL')}catch(e){}};for(const s of['SIGINT','SIGTERM','SIGHUP'])process.on(s,()=>{kids.forEach(stop);process.exit(130)});
function run(f){return new Promise(done=>{const t=Date.now();let out='',late=false,over=false;const p=spawn(f.endsWith('.py')?'python3':process.execPath,[path.join(__dirname,f),...(ARGS[f]||[])],{stdio:['ignore','pipe','pipe'],detached:true,env:(({ENGINE,HEXPAGE,...e})=>e)(process.env)});kids.add(p);
  const tm=setTimeout(()=>{late=true;stop(p)},LIMIT),end=ok=>{if(over)return;over=true;kids.delete(p);clearTimeout(tm);console.log(`${ok?'ok  ':'FAIL'} ${f.padEnd(14)}${secs(t).padStart(6)}`);if(!ok){bad.push(f);console.log((out.trimEnd()+(late?'\nstopped: it took too long':'')).replace(/^/gm,'     | '))}done()};
  for(const s of[p.stdout,p.stderr]){s.setEncoding('utf8');s.on('data',x=>out+=x)}
  p.on('error',e=>{out+=e.message;end(false)});p.on('close',c=>end(c===0))})}
(async()=>{const apart=jobs>1?queue.filter(f=>WAITS.includes(f)):[],rest=queue.filter(f=>!apart.includes(f)),lane=async()=>{while(rest.length)await run(rest.shift())};
  await Promise.all([...apart.map(run),...Array.from({length:jobs},lane)]);
  console.log(`${bad.length?'FAIL: '+bad.join(', '):`PASS: ${queue.length} suites`}, ${secs(t0)}`);process.exit(bad.length?1:0)})();

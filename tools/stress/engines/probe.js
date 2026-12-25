// The engine-agnostic half of the cross-engine check. The same text runs in Node (driver.js) and in a page (worker.py, page built by cross.py),
// so every engine plays exactly the same code. It defines HexProbe; HexProbe.make(L,mkBot,opt) gives the jobs cross.py asks for.
// L: the rules (names below, read out of the page's rules slice), mkBot: tests/bot.js (patched by cross.py, see there), opt.perturb: the self-test switch.
(function(root){
const NAMES=['newState','wake','apply','mkHero','CL','SK','FO','live','paths','validTarget','skillOk','cellsWithin','hd','I','W','H','mapOf','canEnd','owners','heroAt','downAt','mendAt','foeAt','occupied','rise','vis','scale','apMax','getMap','populate','roomFoes','rng','SIGHT','FLOORS','FLAT','SLOTS','RAR','BAG','ST','WF','AF','genItem','itemTxt','itemKind','worth','canUse','gear','skRange','sight','wear','stow','dropLoot','hitFoe','poison','migrate','okState','loadState','enemyPhase','useful','canStill','sees','seenFrom','field','EL','elite','foeName','foeMv','foeTakes','heroTakes','blast','preview','previewTxt','intent','intentTxt','threat','effects','chooseTarget','fcanHit','UP','skOf','cool','skTxt','upTxt','upGain','upDiff','upHas','rollUps','LVHP','THEME','themeOf','POOL','AIL','ail','ailing','cure','layTraps','trapAt','runeDmg','runeHit','aimAt','foeSteps','reveal','doze','foesAct','foeTurn','onGuard','nb','waiting','Math','Date'];
const CLOCK=1767000000000;// Date.now in every engine (newState writes it into the state)
// 64-bit string hash (two 32-bit halves, integer arithmetic only), so it is the same in every engine. Only ever compared, never stored
function hash(s){let a=0xdeadbeef,b=0x41c6ce57;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);a=Math.imul(a^c,2654435761);b=Math.imul(b^c,1597334677)}
  a=Math.imul(a^(a>>>16),2246822507)^Math.imul(b^(b>>>13),3266489909);b=Math.imul(b^(b>>>16),2246822507)^Math.imul(a^(a>>>13),3266489909);
  return (b>>>0).toString(16).padStart(8,'0')+(a>>>0).toString(16).padStart(8,'0')+':'+s.length}
function make(L,mkBot,opt){opt=opt||{};const P=opt.perturb||{};
  L.Date.now=()=>CLOCK;
  const seed=s=>{L.Math.random=L.rng(s)};// the one seeded PRNG for startRun, uidStr and the bot, the same in every engine
  const dump=m=>JSON.stringify([[...m.t],m.rooms,m.end]);// as tests/floors.js
  // Maps: list of [seed,floor]. Returns the dumps (raw: for the floors.js fingerprint) or their hashes
  function maps(list,raw){return list.map(([k,f],i)=>{let d=dump(L.getMap(k,f));
    if(P.map&&P.map[0]===k&&P.map[1]===f){const m=L.getMap(k,f),t=[...m.t],j=t.findIndex(v=>v);t[j]=t[j]?0:1;d=JSON.stringify([t,m.rooms,m.end])}// self-test: one tile flipped in this engine
    return raw?d:hash(d)})}
  // A populated floor as tests/floors.js makes it: n heroes, seed s*7717, floor f; ids from the seeded PRNG. Returns the state JSON (raw) or its hash
  function pops(list,raw){const CLS=Object.keys(L.CL);return list.map(([s,f,n])=>{seed(s*131+f*17+n);const S=L.newState('t','p');for(let i=0;i<n;i++)L.apply(S,'p',{t:'add',cls:CLS[(s+i)%CLS.length],name:'a'+i});
    S.phase='play';S.seed=S.lseed=S.useed=s*7717;S.floor=f;L.populate(S);const j=JSON.stringify(S);return raw?j:hash(j)})}
  // Number to text in base 36, the only engine-defined conversion the rules use (uidStr). n values of the rules' PRNG (32-bit fractions) and n with full 53-bit mantissas
  function nums(n){const a=L.rng(12345),b=L.rng(999),o=[];for(let i=0;i<n;i++)o.push(a().toString(36));
    for(let i=0;i<n;i++){const x=(Math.floor(b()*2097152)*4294967296+Math.floor(b()*4294967296))/9007199254740992;o.push(x.toString(36))}return o}
  // What a player is shown in a fight: every awake foe's card (intent, its words, its threat zone) and every damage preview. Run on its own dice, so it never changes the run
  function view(S,step){if(S.mode!=='combat')return'';const keep=L.Math.random;L.Math.random=L.rng(step*7919+1);try{const o=[];
      for(const f of S.foes)if(f.awake){const it=L.intent(S,f);o.push([f.id,it,L.intentTxt(S,f,it),L.threat(S,f,it)])}
      for(const h of S.heroes)if(!h.down)for(const id of L.CL[h.cls].sk)for(const f of S.foes)if(f.awake){const p=L.preview(S,h,id,f);if(p)o.push([h.id,id,f.id,p,L.previewTxt(S,h,id,f,null,L.foeName(f))])}
      return JSON.stringify(o)}finally{L.Math.random=keep}}
  // A whole bot run, as tests/sim.js plays it. Every action that counts (including the party room and forced rounds) is hashed: the full state as JSON, and the fight view.
  // spec: {n heroes, p players, k (class offset), seed, limit, iv (hash the view), stop (return the states around this action and end there)}
  function run(spec){const {n,p,k,limit=4000,iv=true,stop=0}=spec,CLS=Object.keys(L.CL),uids=Array.from({length:p},(_,i)=>'p'+i),hs=[],vs=[],acts=[];
    let step=0,prev='',out=null,planted=false;const L2=Object.assign({},L),B=mkBot(L2),STOP={};
    L2.apply=(S,u,a)=>{const ok=L.apply(S,u,a);if(!ok)return ok;step++;
      if(P.run&&P.run.seed===spec.seed&&P.run.step===step){const f=S.foes.find(x=>x.hp>1);if(f)f.hp--;else S.heroes[0].hp++}// self-test: one hit point off in this engine
      const j=JSON.stringify(S);let v=iv?view(S,step):'';
      if(P.view&&P.view.seed===spec.seed&&step>=P.view.step&&v&&!planted){planted=true;v=v.replace(/"d":(\d+)/,(m,d)=>'"d":'+(+d+1))}// self-test: one foe card or preview off by one damage in this engine
      hs.push(hash(j));vs.push(hash(v));acts.push(u+' '+JSON.stringify(a));
      if(step===stop){out={step,uid:u,a,before:prev,after:j,view:v};throw STOP}prev=j;return ok};
    B.seedAll(spec.seed);let res,err='';const S=L.newState('t','p0');
    try{for(let i=0;i<n;i++)L2.apply(S,uids[i%p],{t:'add',cls:CLS[(i+k)%CLS.length],name:'H'+i});if(!L2.apply(S,'p0',{t:'start'}))throw new Error('start failed');
      res=B.play(S,uids,limit,(S,a)=>B.check(S,a))||S.phase}catch(e){if(e===STOP)return out;res='error';err=String(e&&e.stack||e).slice(0,400)}
    if(stop)return{step,missing:true};
    return{res,err,floor:S.floor,steps:step,hs,vs,acts,end:hash(JSON.stringify(S))}}
  function env(){return{ua:typeof process!=='undefined'&&process.versions&&process.versions.node?'node '+process.version+' (V8 '+process.versions.v8+')':navigator.userAgent,sqrt3:L.Math.sqrt(3),clock:L.Date.now()}}
  return{env,maps,pops,nums,run}}
const api={NAMES,make,hash};if(typeof module!=='undefined'&&module.exports)module.exports=api;root.HexProbe=api})(typeof globalThis!=='undefined'?globalThis:this);

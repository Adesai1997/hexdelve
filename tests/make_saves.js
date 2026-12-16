// Writes saves as a shipped version of the game made them, for tests/saves.js. The same version always gives the same file.
// Usage: node tests/make_saves.js <git revision>...   writes tests/saves/<short sha>.json for each
// Run it for the version that is live before its save version is left behind, and never edit the files by hand
const fs=require('fs'),path=require('path'),vm=require('vm'),{execFileSync}=require('child_process');
const git=(...a)=>execFileSync('git',a,{cwd:path.join(__dirname,'..'),encoding:'utf8',maxBuffer:1<<26}),TRIES=12,DIR=path.join(__dirname,'saves');
const names=['newState','apply','CL','SK','W','H','I','hd','los','nb','SIGHT','rng','mapOf','paths','canEnd','cellsWithin','heroAt','foeAt','validTarget','skillOk','field','seenFrom','sees','skOf','skRange','mendAt','canUse','worth','Math'];
function rules(rev){const src=git('show',rev+':index.html'),a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');if(a<0||b<0)throw new Error('rule markers missing from index.html at '+rev);
  const ctx={module:{exports:{}},console};vm.createContext(ctx);vm.runInContext(src.slice(a,b)+'\nmodule.exports={'+names.map(n=>`${n}:typeof ${n}!=='undefined'?${n}:undefined`).join(',')+'};',ctx);const L=ctx.module.exports,kept=new WeakMap(),old=(k,f)=>{if(!L[k])L[k]=f};
  // What the bot asks for and the first versions did not have yet
  old('sees',(m,...p)=>L.los(m,...p));old('seenFrom',(m,x,y,r)=>{const c=kept.get(m)||kept.set(m,{}).get(m),k=r+':'+L.I(x,y);return c[k]||(c[k]=L.cellsWithin(x,y,r).filter(([a,b])=>L.los(m,x,y,a,b)).map(([a,b])=>L.I(a,b)))});
  old('skOf',(h,id)=>L.SK[id]);old('skRange',(h,sk)=>sk.r||1);old('mendAt',(S,x,y)=>L.heroAt(S,x,y));old('canUse',()=>false);old('worth',()=>0);return L}
const worn=S=>S.heroes.reduce((n,h)=>n+Object.values(h.eq||{}).filter(Boolean).length+h.items.length,0)+(S.bag||[]).length,marks=S=>[...S.heroes,...S.foes].reduce((n,u)=>n+Object.keys(u.st).length+Object.keys(u.cd||{}).length,0);
const sum=(a,f)=>a.reduce((n,x)=>n+f(x),0),downs=S=>S.heroes.filter(h=>h.down).length,fight=S=>S.phase==='play'&&S.mode==='combat',walk=S=>S.phase==='play'&&S.mode==='explore';
// One save of each. n: heroes, solo: on one device, pts: how much there is in this state to get wrong (0: not what we want). The best of TRIES runs is kept
const WANT={
  'one hero with loot':{n:1,solo:1,pts:S=>walk(S)&&S.floor>1&&(1+worn(S)+(S.found?20:0))},
  'one hero in a fight':{n:1,solo:1,pts:S=>fight(S)&&S.floor>1&&S.heroes[0].hp<S.heroes[0].mhp&&(1+marks(S)+sum(S.foes,f=>f.el?3:0))},
  'a fight with fallen heroes':{n:3,pts:S=>fight(S)&&downs(S)>0&&(1+4*downs(S)+marks(S)+5*Object.keys(S.ready).length)},
  'six heroes on the second floor':{n:6,pts:S=>walk(S)&&S.floor===2&&(1+worn(S)+sum(S.heroes,h=>(h.pick||[]).length)+(S.traps||[]).length+(S.vault>0?5:0))},
  'the last floor':{n:6,pts:S=>fight(S)&&S.floor===3&&S.foes.some(f=>f.kind==='warden'&&f.awake)&&(1+marks(S)+worn(S)+sum(S.foes,f=>f.el?5:0))},
  'won':{n:4,pts:S=>S.phase==='won'&&1+worn(S)},
  'lost':{n:2,solo:1,pts:S=>S.phase==='lost'&&S.floor*20+worn(S)}
};
function make(rev){const sha=git('rev-parse','--short=7',rev+'^{commit}').trim(),[date,title]=git('log','-1','--format=%ct%n%s',sha).split('\n'),L=rules(sha),B=require('./bot.js')(L),cls=Object.keys(L.CL),states={},t0=+date*1000,die=parseInt(sha,16)%1e6;// each version throws its own dice
  const party=(n,solo,k)=>{const S=L.newState(solo?'solo':'k7m2q',solo?'solo':'p0'),uids=solo?['solo']:['p0','p1','p2'].slice(0,n);S.created=t0;if(solo)S.solo=true;for(let i=0;i<n;i++){L.apply(S,uids[i%uids.length],{t:'add',cls:cls[(i+k)%6],name:['Ana','Bo','Cy','Dee','Eli','Fay'][i]});note(S)}return{S,uids}};
  // What the page itself writes with every action
  const note=S=>{S.rev++;if(S.did&&!S.solo){S.f++;S.at=t0+S.rev*9000;S.did=[...S.did,Math.random().toString(36).slice(2,9)].slice(-20)}};
  B.seedAll(die);states['a party in the lobby']=party(4,0,0).S;
  Object.keys(WANT).forEach((name,w)=>{const{n,solo,pts}=WANT[name];let best=0;for(let k=0;k<TRIES;k++){B.seedAll(die+1000*(w+1)+k);const{S,uids}=party(n,solo,k);L.apply(S,uids[0],{t:'start'});note(S);B.play(S,uids,4000,S=>{note(S);const p=pts(S)||0;if(p>best){best=p;states[name]=JSON.parse(JSON.stringify(S))}})}
    if(!best)console.warn(`note: ${sha} has no save for “${name}”`)});
  fs.mkdirSync(DIR,{recursive:true});const out=JSON.stringify({rev:sha,title,v:states['a party in the lobby'].v,states})+'\n';fs.writeFileSync(path.join(DIR,sha+'.json'),out);console.log(`${sha}  ${Object.keys(states).length} saves, ${Math.round(out.length/1024)} KB  ${title}`)}
if(process.argv.length<3){console.error('Usage: node tests/make_saves.js <git revision>...');process.exit(1)}
process.argv.slice(2).forEach(make);

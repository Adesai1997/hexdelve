// Writes what the JavaScript rules in index.html do, for the C# port to match: maps, items, and whole bot-played runs step by step.
// Usage: node make_fixtures.js <out dir> [runs per party size=6] [seed=20261220]
//        node make_fixtures.js --dump <run> <step> [runs] [seed]   prints the state after that step, to compare by hand
// Ids come from a counter instead of Math.random, so both sides make the same ones. Everything else is the shipped rules, unchanged.
const fs=require('fs'),path=require('path'),vm=require('vm'),crypto=require('crypto');
const src=fs.readFileSync(path.join(__dirname,'..','..','index.html'),'utf8');
const a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');
if(a<0||b<0)throw new Error('rule markers missing from index.html');
const UID='const uidStr=()=>Math.random().toString(36).slice(2,9);';
let rules=src.slice(a,b);if(!rules.includes(UID))throw new Error('uidStr changed in index.html: update make_fixtures.js and Rules.NewId');
rules=rules.replace(UID,'let __n=0;const uidStr=()=>(++__n).toString(36).padStart(7,"0");const __idGet=()=>__n,__idSet=n=>{__n=n};');
const names=['newState','apply','mkHero','CL','SK','UP','FO','live','paths','validTarget','skillOk','cellsWithin','hd','I','W','H','mapOf','canEnd','owners','heroAt','downAt','mendAt','foeAt','occupied','vis','getMap','populate','rng','SIGHT','SLOTS','genItem','itemTxt','itemKind','worth','canUse','gear','skRange','sight','skOf','cool','skTxt','upTxt','upGain','upDiff','upHas','upVoid','rollUps','useful','canStill','sees','seenFrom','field','preview','previewTxt','intent','intentTxt','threat','effects','aimAt','runeHit','layTraps','__idGet','__idSet','Math'];
const ctx={module:{exports:{}},console};vm.createContext(ctx);
vm.runInContext(rules+'\nmodule.exports={'+names.map(n=>`${n}:typeof ${n}!=='undefined'?${n}:undefined`).join(',')+'};',ctx);
const L=ctx.module.exports;

// JSON with keys in code-unit order, and its hash: the two sides compare these
const canon=v=>Array.isArray(v)?'['+v.map(canon).join(',')+']':v&&typeof v==='object'?'{'+Object.keys(v).filter(k=>v[k]!==undefined).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}':JSON.stringify(v===undefined?null:v);
const hash=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex').slice(0,16);

// What the page would show about a state: intents, threats, previews, skill and upgrade texts. Ids used up on copies are given back
function ui(S){const o=[],n=L.__idGet();
  for(const f of S.foes){o.push('it '+f.id+' '+L.intentTxt(S,f));if(f.awake){const t=L.threat(S,f);o.push('th '+t.go.join(',')+'|'+t.hit.join(','))}o.push('ef '+L.effects(f).join(' '))}
  for(const h of S.heroes){o.push(`hero ${h.id} sight ${L.sight(h)} rh ${L.runeHit(S,h)} cs ${L.canStill(S,h)?1:0} ef ${L.effects(h).join(' ')}`);
    for(const id of[...L.CL[h.cls].sk,'revive']){o.push(`sk ${id} ${L.skTxt(h,id)} u${L.useful(S,h,id)?1:0} ok${L.skillOk(S,h,id)?1:0}`);
      for(const f of S.foes){const a=L.aimAt(S,h,id,f);o.push('aim '+(a?a.join(','):'-')+' '+L.previewTxt(S,h,id,f,a||undefined))}}
    for(const u of Object.keys(L.UP))if(L.upHas(h,u))o.push(`up ${u} ${L.upTxt(h,u)} ${L.upGain(u)} v${L.upVoid(h,u)?1:0}`)}
  L.__idSet(n);return o.join('\n')}

const CLS=Object.keys(L.CL);
// Actions the bot never sends, many of them refused: other players' heroes, wrong rounds and fights, odd hexes, unknown skills, a stranger
const R=()=>Math.random(),pick=a=>a[Math.floor(R()*a.length)];
function extra(S,uids){const u=pick([...uids,'stranger']),h=pick(S.heroes)||{},hm=pick(S.heroes.filter(x=>x.owner===u))||h,bag=S.bag||[];
  const opts=[()=>({t:'unequip',h:hm.id,slot:pick(['weapon','armor','trinket','hat'])}),()=>({t:'drop',id:(pick(bag)||{}).id||'i999'}),()=>({t:'equip',h:hm.id,id:(pick(bag)||{}).id}),
    ()=>({t:'pick',h:hm.id,id:pick(hm.pick&&hm.pick.length?hm.pick:Object.keys(L.UP)),of:R()<.5?undefined:R()<.5&&hm.pick?hm.pick.join():'x'}),
    ()=>({t:'force',r:R()<.5?S.round:undefined,fc:R()<.7?S.fc:S.fc+1,now:R()<.5?S.at+120001:S.at+1000}),()=>({t:'end',r:S.round+(R()<.5?0:1),fc:R()<.8?S.fc:undefined}),
    ()=>({t:'move',h:h.id,x:Math.floor(R()*28)-1,y:Math.floor(R()*20)-1}),()=>({t:'move',h:hm.id,x:2.5,y:3}),
    ()=>({t:'skill',h:hm.id,s:pick([...(L.CL[hm.cls]?L.CL[hm.cls].sk:[]),'revive','strike','zap']),x:Math.floor(R()*26),y:Math.floor(R()*18)}),
    ()=>({t:'descend',h:hm.id}),()=>({t:'end',k:'nope'}),()=>({t:'end',k:S.seed+':'+S.floor,r:S.round}),()=>({t:'rm',id:h.id,o:R()<.5?undefined:h.owner}),
    ()=>({t:'add',cls:pick([...CLS,'bard']),name:'X'}),()=>({t:'start'}),()=>({t:'leave'}),()=>R()<.1?{t:'lobby'}:{t:'nothing'},
    // Fields of the wrong type: JavaScript compares them and they never match, so these are refused. A name that is not text gives the class name
    ()=>({t:'end',r:String(S.round)}),()=>({t:'end',k:5}),()=>({t:'end',fc:true}),()=>({t:'end',r:S.round,fc:[S.fc]}),()=>({t:'rm',id:h.id,o:5}),
    ()=>({t:'pick',h:hm.id,id:(hm.pick||[])[0],of:hm.pick}),()=>({t:'pick',h:hm.id,id:(hm.pick||[])[0],of:7}),()=>({t:'move',h:5,x:3,y:3}),()=>({t:'move',h:hm.id,x:1e20,y:3}),
    ()=>({t:'skill',h:hm.id,s:['strike'],x:hm.x,y:hm.y}),()=>({t:'force',now:'soon'}),()=>({t:'equip',h:hm.id,id:{}}),()=>({t:'add',cls:pick(CLS),name:{n:1}}),()=>({t:7}),
    ()=>({t:'drop',id:true}),()=>({t:'unequip',h:hm.id,slot:0}),()=>({t:'descend',h:[hm.id]})];
  return[R()<.04?null:u,pick(opts)()]}

function runs(N,SEED,onStep){const B=require(path.join(__dirname,'..','..','tests','bot.js'));let r=0;
  for(const n of[1,2,3,4,5,6])for(let k=0;k<N;k++,r++){
    let step=0,busy=false;const players=Math.min(n,3),uids=Array.from({length:players},(_,i)=>'p'+i);
    const rec=(S,u,act)=>{const ok=L.apply(S,u,act);onStep(r,step++,S,u,act,ok);return ok};
    const LW={...L,apply:(S,u,act)=>{if(!busy&&R()<.12){busy=true;const[eu,ea]=extra(S,uids);rec(S,eu,ea);busy=false}return rec(S,u,act)}};const bot=B(LW);
    bot.seedAll(SEED+n*1e5+k);L.__idSet(0);const S=L.newState('t','p0');S.created=1766200000000;S.at=1766200000000;if(n===1&&k%2===0)S.solo=true;onStep(r,-1,S);
    for(let i=0;i<n;i++)LW.apply(S,uids[i%players],{t:'add',cls:CLS[(i+k)%6],name:i===1?' \u202eOdd\u202c name that is too long ':'H'+i});
    LW.apply(S,'p0',{t:'start'});bot.play(S,uids,4000,()=>{});
    // A second run from the same party room: back to the lobby, heroes taken out, a player leaving, one more hero
    if(S.phase!=='lobby')LW.apply(S,'p1',{t:'lobby'}),LW.apply(S,'p0',{t:'lobby'});
    LW.apply(S,'stranger',{t:'rm',id:S.heroes[0]&&S.heroes[0].id});if(S.heroes.length>1)LW.apply(S,'p0',{t:'rm',id:S.heroes[S.heroes.length-1].id});
    if(players>1)LW.apply(S,'p1',{t:'leave'});LW.apply(S,'p0',{t:'add',cls:'cleric',name:'Late'});
    if(LW.apply(S,'p0',{t:'start'}))bot.play(S,uids,600,()=>{})}}

const arg=process.argv.slice(2);
if(arg[0]==='--dump'){const want=+arg[1],at=+arg[2];runs(+arg[3]||6,+arg[4]||20261220,(r,s,S)=>{if(r===want&&s===at){console.log(JSON.stringify(S,null,1));process.exit(0)}});process.exit(1)}

const out=arg[0];if(!out)throw new Error('usage: node make_fixtures.js <out dir>');fs.mkdirSync(out,{recursive:true});
const N=+arg[1]||6,SEED=+arg[2]||20261220;

// Maps: every floor of 300 seeds, and runes laid on them
{const lines=[];for(let s=0;s<300;s++)for(let f=1;f<=3;f++){const seed=s*7919+13,m=L.getMap(seed,f);
  const t=L.layTraps(m,L.rng(seed*17+f*977));lines.push(JSON.stringify({seed,f,h:hash(canon({t:Array.from(m.t).join(''),rooms:m.rooms.map(o=>({x:o.x,y:o.y,r:o.r,cells:o.cells})),end:m.end,traps:t}))}))}
  fs.writeFileSync(path.join(out,'maps.jsonl'),lines.join('\n')+'\n')}
// Items: every level, slot and class, with and without a quality bonus and a lowest rarity
{const lines=[],slots=[undefined,'weapon','armor','trinket'];let s=0;for(let l=0;l<=11;l++)for(const slot of slots)for(const cls of[undefined,...CLS])for(const q of[0,1])for(const min of[0,1,3]){s++;
  const o={id:'i'+s,slot,cls,q,min},it=L.genItem(L.rng(s*2654435761),l,o);lines.push(JSON.stringify({seed:s*2654435761,l,o,it:canon(it)}))}
  fs.writeFileSync(path.join(out,'items.jsonl'),lines.join('\n')+'\n')}
// Numbers as JavaScript writes them: tiny, huge, negative, fractional
{const v=[0,-0,1,-3,0.5,1.5,-2.5,0.1,1/3,2/3,1e-6,1e-7,0.00001,123.456,1e20,1e21,1.5e21,9.3e18,2**53,2**53+2,-(2**60),1766200000000,0.000123,5e-324,1.7976931348623157e308,-1e-7,12345678901234567890];
  for(let i=1;i<200;i++)v.push(Math.sin(i)*10**((i%40)-20),i/7,-i*1e15/3);
  fs.writeFileSync(path.join(out,'numbers.jsonl'),v.map(x=>JSON.stringify({v:x,s:String(x)})).join('\n')+'\n')}
// Runs: the state's hash after every action, and what the page would show every few actions
const seen=new Set(),tally={},EV={won:/Depths are yours/,lost:/party has fallen/,'floor 3':/^Floor 3/,burst:/bursts\./,'warden calls':/calls up its servants/,rune:/rune/,shrine:/shrine/,vault:/treasure vault/,carried:/carried .* along/,away:/: away\./,'called early':/called early/,upgrade:/ chooses /,equip:/ equips /,'take off':/ takes off /,'left behind':/left behind/,revive:/back on their feet/,mend:/ mends /,poison:/suffers from poison|succumbs/,fire:/ burns\./,elite:/an elite:/,'taken out':/taken out of the party/,chest:/opens a chest/};
const count=S=>{for(const l of S.log)if(!seen.has(l)){seen.add(l);for(const k in EV)if(EV[k].test(l.t))tally[k]=(tally[k]||0)+1}};
{let f=null,count0=0,okN=0,acts={};runs(N,SEED,(r,step,S,u,act,ok)=>{if(step>=0){count(S);const k=act.t+(ok?'':' refused');acts[k]=(acts[k]||0)+1;if(ok)okN++}
  if(step<0){if(f)fs.closeSync(f);f=fs.openSync(path.join(out,`run${String(r).padStart(2,'0')}.jsonl`),'w');fs.writeSync(f,JSON.stringify({init:canon(S)})+'\n');return}
  const rec={step,u,a:act,ok,h:hash(canon(S))};if(act.t==='start'&&ok)rec.seed=S.seed;if(step%4===0&&S.phase==='play')rec.ui=hash(ui(S));
  fs.writeSync(f,JSON.stringify(rec)+'\n');count0++});if(f)fs.closeSync(f);console.log(`${count0} steps in ${N*6} runs, ${okN} allowed`);console.log('actions: '+Object.entries(acts).sort().map(([k,v])=>k+' '+v).join(', '));console.log('events: '+Object.entries(tally).map(([k,v])=>k+' '+v).join(', '))}
console.log('fixtures in '+out);

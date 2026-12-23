// Instrumented rules of the current page (PAGE, else the repo's index.html): every real enemy round is traced and held against the foe cards taken just before it.
// Not run by itself: fuzz.js and runs.js load it
const load=require('../load.js'),REPO=load.REPO;
const L=load(),{W,H,I}=L;
const clone=o=>JSON.parse(JSON.stringify(o));
class Bad extends Error{}
const fail=m=>{throw new Bad(m)};
const stats={rounds:0,cards:0,sleeperCards:0,sleeperDoze:0,sleeperDozeFx:0,sleeperTick:0,sleeperPoisonDeath:0,restDoze:0,restFx:0,restPoisonDeath:0,awakePoisonDeath:0,attacks:0,vamp:0,vampHeals:0,bursts:0,slain:0,eliteLoot:0,bossWon:0,blastCards:0,goChecks:0,hitChecks:0,wokenMidRound:0,k:{}};
const H_={check:true,rec:null,last:null};
const active=()=>H_.rec&&H_.rec.active;
const fxOn=st=>['poison','stun','root','vuln'].some(k=>st[k]>0);
L.wrap('foesAct',o=>function(S,last){if(last!==undefined||!H_.rec)return o(S,last);H_.rec.active=true;try{return o(S,last)}finally{H_.rec.active=false;H_.rec.post=JSON.stringify(S)}});
L.wrap('ailing',o=>function(S){if(!active())return o(S);H_.rec.ail=true;try{return o(S)}finally{H_.rec.ail=false}});
L.wrap('foeTurn',o=>function(S,f,near){if(!active())return o(S,f,near);const R=H_.rec,e={t:'turn',id:f.id,x0:f.x,y0:f.y};R.ev.push(e);const pc=R.cur;R.cur=f.id;const r=o(S,f,near);R.cur=pc;e.res=clone(r);e.x=f.x;e.y=f.y;e.hp=f.hp;e.awake=f.awake;e.st=clone(f.st);return r});
L.wrap('doze',o=>function(S,f){if(!active())return o(S,f);const R=H_.rec,e={t:'doze',id:f.id,inTurn:R.cur===f.id,awake0:f.awake};R.ev.push(e);const r=o(S,f);e.res=r;e.x=f.x;e.y=f.y;e.hp=f.hp;e.st=clone(f.st);return r});
L.wrap('attack',o=>function(S,f,t){if(!active())return o(S,f,t);const e={t:'attack',id:f.id,hp0:f.hp,mhp:f.mhp,el:f.el,dmg:f.dmg,h0:S.heroes.map(h=>({id:h.id,hp:h.hp,down:h.down,arm:h.arm,guard:h.st.guard||0}))};H_.rec.ev.push(e);const r=o(S,f,t);e.res=clone(r);e.hp=f.hp;return r});
L.wrap('slain',o=>function(S,f,how){if(!active())return o(S,f,how);const e={t:'slain',id:f.id,how,kind:f.kind,el:f.el};H_.rec.ev.push(e);const r=o(S,f,how);e.phase=S.phase;return r});
L.wrap('dropLoot',o=>function(S,x,y,opts){if(!active())return o(S,x,y,opts);const e={t:'loot',min:opts&&opts.min,p:opts&&opts.p};H_.rec.ev.push(e);const r=o(S,x,y,opts);e.res=r?r.id:null;return r});
L.wrap('burst',o=>function(S,f){if(!active())return o(S,f);H_.rec.ev.push({t:'burst',id:f.id,phase:S.phase});return o(S,f)});
L.wrap('hurt',o=>function(S,h,d){if(!active())return o(S,h,d);H_.rec.ev.push({t:'hurt',id:h.id,d,ail:!!H_.rec.ail});return o(S,h,d)});
L.wrap('enemyPhase',o=>function(S){if(!H_.check)return o(S);
  const mr=L.Math.random;L.Math.random=L.rng(1);/* the cards make servant ids on their copies: keep the caller's dice untouched */const pre=JSON.stringify(S),P0=JSON.parse(pre),cards=S.foes.map(f=>{const c=clone(L.intent(S,f)),txt=L.intentTxt(S,f),th=L.threat(S,f);return{o:c,txt,th:{go:[...th.go],hit:[...th.hit]}}});L.Math.random=mr;
  if(JSON.stringify(S)!==pre)fail('looking at the cards changed the state');
  const rec=H_.rec={ev:[],cur:null,active:false,post:null,ail:false};try{o(S)}finally{H_.rec=null;H_.last=rec}
  roundCheck(P0,cards,rec,S)});
function roundCheck(P0,cards,rec,S){const post=JSON.parse(rec.post),ev=rec.ev,slainAt={};stats.rounds++;
  ev.forEach((e,i)=>{e.i=i;if(e.t==='slain'){if(slainAt[e.id]!=null)fail('a foe was slain twice: '+e.id);slainAt[e.id]=i}});
  const hero=new Map(P0.heroes.map(h=>[h.id,h]));
  P0.foes.forEach((f,i)=>{const c=cards[i],o=c.o,turns=ev.filter(e=>e.t==='turn'&&e.id===f.id),dozes=ev.filter(e=>e.t==='doze'&&e.id===f.id),atks=ev.filter(e=>e.t==='attack'&&e.id===f.id),who=`${f.awake?'awake':'sleeping'} ${f.kind}${f.el?'/'+f.el:''} ${f.id} ${JSON.stringify(f.st)} hp ${f.hp}`;
    if(turns.length>1||dozes.length>1)fail('a foe had two turns in one round: '+who);let real,end=[f.x,f.y];stats.cards++;if(!f.awake)stats.sleeperCards++;
    if(f.awake){if(dozes.length&&!dozes[0].inTurn)fail('an awake foe dozed outside its turn: '+who);
      if(turns.length){const t=turns[0];real=t.res;end=[t.x,t.y];
        if(dozes.length){if(real.k!=='rest'&&real.k!=='poison')fail('a foe dozed and acted (k='+real.k+'): '+who);if(t.x!==f.x||t.y!==f.y||atks.length||real.calls||real.hits.length)fail('a foe dozed and moved or hit: '+who);if(t.awake&&t.hp>0)fail('rested but still awake: '+who);stats.restDoze++;if(fxOn(f.st))stats.restFx++;if(real.k==='poison')stats.restPoisonDeath++}
        else{if(real.k==='rest')fail('rest without a doze: '+who);if(real.k==='poison')stats.awakePoisonDeath++}}}
    else{if(turns.length)fail('a sleeper took a turn: '+who);if(atks.length)fail('a sleeper attacked: '+who);
      if(dozes.length){const d=dozes[0];real={k:d.res==='poison'?'poison':'asleep',calls:0,hits:[]};if(d.x!==f.x||d.y!==f.y)fail('a sleeper moved: '+who);stats.sleeperDoze++;if(fxOn(f.st))stats.sleeperDozeFx++;if(f.st.poison>0)stats.sleeperTick++;if(d.res==='poison')stats.sleeperPoisonDeath++;if(d.awake0)stats.wokenMidRound++}}
    if(!real){if(slainAt[f.id]!=null){real={k:'blast',calls:0,hits:[]};stats.blastCards++}else if(post.phase!=='play')real={k:f.awake?'none':'asleep',calls:0,hits:[]};else fail('a living foe was passed over: '+who)}
    stats.k[real.k]=(stats.k[real.k]||0)+1;
    const card={...o};delete card.x;delete card.y;
    if(JSON.stringify(card)!==JSON.stringify(real))fail(`card and round disagree: card ${JSON.stringify(o)}, round ${JSON.stringify(real)}, ${who}`);
    if(o.x!==end[0]||o.y!==end[1])fail(`card ends on ${o.x},${o.y}, round on ${end}: ${who}`);
    if(/undefined|NaN|null/.test(c.txt))fail('card text: '+c.txt);
    if(!f.awake&&!['Asleep. It has not noticed you.','Asleep, but likely to die of poison this round.','Asleep, but likely to die of poison this round, and to burst.','Likely to be caught in a blast before it acts.','Likely to be caught in a blast before it acts, and to burst.'].includes(c.txt))fail('odd text for a sleeper: '+c.txt);
    const th=c.th;
    if(!f.awake||f.st.stun){if(th.go.length||th.hit.length)fail('threat for a sleeper or stunned foe is not empty');if(end[0]!==f.x||end[1]!==f.y||atks.length)fail('a sleeper or stunned foe moved or hit: '+who)}
    else{stats.goChecks++;if(!th.go.includes(I(end[0],end[1])))fail(`threat go lacks the hex the foe ends on (${end}): ${who}`);if(f.st.root&&(end[0]!==f.x||end[1]!==f.y))fail('a rooted foe moved');
      for(const a of atks)for(const x of a.res){const h=hero.get(x.id);stats.hitChecks++;if(!th.hit.includes(I(h.x,h.y)))fail('hit outside the threat area: '+who)}}
    const fin=turns[0]||dozes[0];
    if(fin&&fin.hp>0)for(const k of['poison','stun','root','vuln']){const b=f.st[k]||0,a=fin.st[k]||0;if(a!==Math.max(0,b-1))fail(`clock ${k} went ${b} -> ${a} (${real.k}): ${who}`)}
    if(fin&&fin.t==='doze'&&!ev.some(e=>e.t==='burst')&&fin.hp>0&&fin.hp!==f.hp-(f.st.poison>0?f.st.pd:0))fail(`a dozing foe went from ${f.hp} to ${fin.hp} HP: ${who}`);
    if(fin&&f.st.poison>0&&f.hp<=f.st.pd&&!ev.some(e=>e.t==='burst'&&e.i<fin.i)&&!ev.some(e=>e.t==='turn'&&e.res&&e.res.k==='mend'&&e.res.w===f.id)&&real.k!=='poison')fail('poison should have killed: '+who)});
  // every blow against the rule text, and vampiric healing only by health really taken
  for(const a of ev.filter(e=>e.t==='attack')){let took=0;for(const x of a.res){const h=a.h0.find(q=>q.id===x.id),d=Math.max(1,a.dmg-h.arm-(h.guard?2:0));if(x.d!==d)fail(`a blow of ${x.d}, expected ${d}`);took+=Math.min(d,h.hp);if(x.down!==(h.hp-d<=0))fail('down flag on a hit')}
    stats.attacks++;const exp=a.el==='vampiric'?Math.min(a.mhp,a.hp0+took):a.hp0;if(a.el==='vampiric'){stats.vamp++;if(exp>a.hp0)stats.vampHeals++}if(a.hp!==exp)fail(`vampiric heal: ${a.hp0} -> ${a.hp}, expected ${exp} (mhp ${a.mhp}, took ${took})`)}
  for(const e of ev.filter(e=>e.t==='slain')){const nx=ev[e.i+1],boss=L.FO[e.kind].boss,elite=e.el&&L.EL[e.el];stats.slain++;
    if(boss){if(e.phase!=='won')fail('the boss died and the run is not won');stats.bossWon++;continue}
    if(!nx||nx.t!=='loot')fail('no loot roll after a kill ('+e.how+')');if(elite){if(!nx.res||nx.min!==1)fail('an elite dropped nothing ('+e.how+')');stats.eliteLoot++}
    if(e.el==='explosive'){const b=ev[e.i+2];if(!b||b.t!=='burst'||b.id!==e.id)fail('an explosive foe did not burst ('+e.how+')');stats.bursts++}}
  P0.heroes.forEach((h,k)=>{const hs=ev.filter(e=>e.t==='hurt'&&e.id===h.id),sum=hs.reduce((a,e)=>a+e.d,0),ph=post.heroes[k],pd=h.st.poison&&!h.down?h.st.pd||0:0,bd=h.st.burn&&!h.down&&h.hp-pd>0?h.st.bd||0:0;
    if(h.down){if(hs.length||!ph.down)fail('a fallen hero was hurt or got up in the enemy turn');return}
    if(ph.hp!==Math.max(0,h.hp-sum))fail(`hero ${h.id} went ${h.hp} -> ${ph.hp}, hurt for ${sum}`);if(hs.filter(e=>e.ail).reduce((a,e)=>a+e.d,0)!==pd+bd)fail('ailment damage on a hero')});
  if(S.foes.some(f=>!(f.hp>0)))fail('a dead foe is left after the round')}
// What must hold after every action
function inv(S){const at=new Set(),m=L.mapOf(S),num=(v,w)=>{if(typeof v!=='number'||!Number.isFinite(v))fail(`${w} is ${v}`)},fxs=(u,w)=>{for(const k in u.st){num(u.st[k],w+'.st.'+k);if(u.st[k]<0||!Number.isInteger(u.st[k]))fail(`${w} effect ${k} is ${u.st[k]}`)}},
  stand=(u,w)=>{const k=I(u.x,u.y);if(!m.t[k])fail(w+' inside a wall');if(at.has(k))fail('two living units on hex '+u.x+','+u.y);at.add(k)};
  for(const k of['seed','floor','round','rc','fc'])num(S[k],k);
  for(const h of S.heroes){for(const k of['hp','mhp','pow','arm','mv','ap','mp','x','y','lvl'])num(h[k],'hero.'+k);if(h.hp<0||h.hp>h.mhp)fail(`hero health ${h.hp}/${h.mhp}`);if(!!h.down!==(h.hp===0))fail(`hero down=${h.down} with ${h.hp} HP`);if(h.ap<0||h.mp<0)fail('negative AP or MP');fxs(h,'hero');for(const k in h.cd){num(h.cd[k],'cd');if(h.cd[k]<=0)fail('cooldown '+h.cd[k])}if(h.down){if(!m.t[I(h.x,h.y)])fail('body in a wall')}else stand(h,'hero')}
  for(const f of S.foes){for(const k of['hp','mhp','dmg','arm','x','y'])num(f[k],'foe.'+k);if(!(f.hp>0))fail('a dead foe is kept');if(f.hp>f.mhp)fail(`foe health ${f.hp}/${f.mhp}`);if(typeof f.awake!=='boolean')fail('awake is '+f.awake);fxs(f,'foe');stand(f,'foe')}
  if(S.phase==='play'){if(S.heroes.every(h=>h.down))fail('the run goes on with nobody standing');if(S.mode==='combat'&&!S.foes.some(f=>f.awake))fail('a fight without an awake foe');if(S.mode==='explore'&&S.heroes.some(h=>h.down))fail('a fallen hero outside combat')}
  if(!S.traps.every(Number.isInteger))fail('odd rune')}
module.exports={L,H_,stats,inv,fail,Bad,clone,fxOn,REPO,load};

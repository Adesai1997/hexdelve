// The bot that plays the rules by itself, shared by sim.js, saves.js and make_saves.js. Usage: require('./bot.js')(L), with L the rules
// make_saves.js also runs it on the rules of older versions, so what they lack (traps, choices, a bag) is allowed for here
const LAPSE=process.env.LAPSE!=null?+process.env.LAPSE:.25;// share of turns a hero loses to a mistake. Set so that parties of 3 and more win about as often as with the first bot
module.exports=L=>{const {W,I}=L,runes=S=>S.traps||[],walks=new WeakMap();// walks: steps since the last stairs, kept off the state so that saves stay clean
const seedAll=s=>{Math.random=L.Math.random=L.rng(s)};// dice for the bot and for the run seed
// What must hold after every action
function check(S,a){if(S.phase!=='play')return;const at=new Set(),m=L.mapOf(S),bad=t=>{throw new Error(`${t} after ${JSON.stringify(a)} on floor ${S.floor}, seed ${S.seed}`)};
  for(const u of[...S.heroes.filter(h=>!h.down),...S.foes]){const k=I(u.x,u.y);if(at.has(k))bad('two living units on hex '+u.x+','+u.y);at.add(k);if(!m.t[k])bad('a unit inside a wall');if(!(u.hp>0))bad('a living unit without health')}
  for(const h of S.heroes)if(h.down&&(h.hp!==0||!m.t[I(h.x,h.y)]))bad('a broken fallen hero');if(S.mode==='explore'&&S.heroes.some(h=>h.down))bad('a fallen hero outside combat');if(S.heroes.every(h=>h.down))bad('the run goes on with nobody standing');if(S.mode==='combat'&&!S.foes.some(f=>f.awake))bad('a fight without foes')}
function bot(S,uid){const mine=S.heroes.filter(h=>h.owner===uid&&!h.down);
  if(S.mode==='explore'){for(const h of mine)if(h.pick&&h.pick.length)return{t:'pick',h:h.id,id:h.pick[Math.floor(Math.random()*h.pick.length)]};
    for(const h of mine)for(const it of S.bag||[])if(L.canUse(h,it)&&L.worth(it)>L.worth(h.eq[it.slot]))return{t:'equip',h:h.id,id:it.id};
    for(const h of mine){const st=S.loot.find(l=>l.k==='stairs');if(st&&h.x===st.x&&h.y===st.y){walks.set(S,0);return{t:'descend',h:h.id}}}
    const h=mine[Math.floor(Math.random()*mine.length)];if(!h)return null;const P=L.paths(S,h),m=L.mapOf(S),goals=[];
    S.loot.filter(l=>!l.used&&l.k!=='stairs').forEach(l=>goals.push(I(l.x,l.y)));
    for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&!runes(S).includes(i)&&L.canEnd(S,i%W,(i/W)|0,h)&&L.seenFrom(m,i%W,(i/W)|0,L.SIGHT).some(k=>m.t[k]&&S.seen[k]!=='1'))goals.push(i);// only hexes that really show something new, or the walk never ends
    const st=S.loot.find(l=>l.k==='stairs');let g=goals.filter(i=>P.d[i]>0);const n=(walks.get(S)||0)+1;walks.set(S,n);if(n>150&&st&&P.d[I(st.x,st.y)]>0)g=[I(st.x,st.y)];
    if(!g.length&&st&&S.seen[I(st.x,st.y)]==='1')g=[I(st.x,st.y)];let best=-1,bd=1e9;for(const i of g)if(P.d[i]>0&&P.d[i]<bd&&L.canEnd(S,i%W,(i/W)|0,h)){bd=P.d[i];best=i}
    return best<0?null:{t:'move',h:h.id,x:best%W,y:(best/W)|0}}
  if(S.ready[uid])return null;
  for(const h of mine){if(L.rng(S.seed+S.floor*7919+S.round*104729+S.heroes.indexOf(h)*31)()<LAPSE)continue;const sks=[...L.CL[h.cls].sk,'revive'].filter(id=>L.skillOk(S,h,id)).sort(()=>Math.random()-.5);
    for(const id of sks){const sk=L.skOf(h,id);
      if(sk.tg==='self'){if(id==='prayer'&&!S.heroes.some(a=>a.hp<a.mhp*.7))continue;if(sk.aoe&&!sk.ally&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=sk.aoe))continue;if(sk.taunt&&!S.foes.some(f=>L.hd(f.x,f.y,h.x,h.y)<=3))continue;return{t:'skill',h:h.id,s:id,x:h.x,y:h.y}}
      const cs=L.cellsWithin(h.x,h.y,L.skRange(h,sk)).filter(([x,y])=>L.validTarget(S,h,id,x,y));let c=null;
      if(sk.tg==='foe')c=cs.sort((a,b)=>L.foeAt(S,a[0],a[1]).hp-L.foeAt(S,b[0],b[1]).hp)[0];
      else if(sk.tg==='ally')c=cs.filter(([x,y])=>{const a=L.mendAt(S,x,y);return a.hp<a.mhp-5})[0];
      else if(sk.tg==='down')c=cs.find(([x,y])=>!S.foes.some(f=>f.awake&&L.hd(f.x,f.y,x,y)<=1));else if(!sk.tp)c=cs.find(([x,y])=>S.foes.filter(f=>L.hd(f.x,f.y,x,y)<=(sk.aoe||0)).length>=2)||cs.find(([x,y])=>L.foeAt(S,x,y));
      if(c)return{t:'skill',h:h.id,s:id,x:c[0],y:c[1]}}
    // Stand where the basic attack reaches a foe, as far off as it allows. Otherwise walk towards the nearest foe, around the rock and not through it
    if(h.mp>0){const P=L.paths(S,h),m=L.mapOf(S),foes=S.foes.filter(f=>f.awake),want=L.skRange(h,L.skOf(h,L.CL[h.cls].sk[0])),way=L.field(S,foes.map(f=>I(f.x,f.y)),new Set(runes(S)));
      const rate=i=>{const x=i%W,y=(i/W)|0,ds=foes.map(f=>L.hd(f.x,f.y,x,y)),hit=foes.some((f,k)=>ds[k]<=want&&(ds[k]<=1||L.sees(m,x,y,f.x,f.y)));return hit?want-Math.min(...ds):100+way[i]};
      let best=-1,bs=rate(I(h.x,h.y));for(let i=0;i<W*L.H;i++)if(P.d[i]>0&&!runes(S).includes(i)&&L.canEnd(S,i%W,(i/W)|0,h)){const s=rate(i);if(s<bs){bs=s;best=i}}
      if(best>=0)return{t:'move',h:h.id,x:best%W,y:(best/W)|0}}}
  return{t:'end'}}
// Plays on until the run is over, limit steps have gone by or nothing moves any more. each(S,a): called after every action that counted. Returns 'stalled' for a fight that does not end
function play(S,uids,limit=4000,each=check){let steps=0,stuck=0,rounds=0;
  while(S.phase==='play'&&steps<limit){steps++;let did=false;
    for(const u of uids){const a=bot(S,u);if(a&&L.apply(S,u,a)){did=true;each(S,a,u)}}
    if(S.mode==='combat')rounds=S.round;if(rounds>300)return'stalled';
    if(!did){if(S.mode==='combat')for(const u of uids)if(S.ready[u]){L.apply(S,u,{t:'force'});break}if(++stuck>40)break}else stuck=0}
  return''}
return{seedAll,check,bot,play}};

// Mutation sample of the pure rules: small faults put into the rules slice of index.html (between the "utilities" and "pixel sprites" markers), one at a time,
// to see which ones the node suites let through. Mutants go into a git worktree's index.html, never into this repo's own file.
// Usage (from anywhere):
//   node tools/stress/mutate/mutate.js gen [N] [SEED]          sample N mutants (default 100, seed 1) into out/mutants.json, print a count by function
//   node tools/stress/mutate/mutate.js run <wt1>[,<wt2>...]     run every sampled mutant, one lane per worktree (made with git worktree add <wt> HEAD --detach if missing)
//                                                              results go to out/results.jsonl as they come (a rerun skips those done) and to out/results.{json,md} at the end
//   node tools/stress/mutate/mutate.js show <id>               the mutated line and its original
//   node tools/stress/mutate/mutate.js put <id> <wt>           write mutant <id> into <wt>/index.html (for probes); put - <wt> writes the original back
//   node tools/stress/mutate/mutate.js report                  out/results.{json,md} from out/results.jsonl
// Suites run cheapest first and stop at the first failure: saves loot upgrades floors odd rules (SUITES=a,b,... to change). sim is left out.
// Operators: < <= > >= flips, === !==, small integer literal +1/-1, && ||, Math.max Math.min, one term of an early-return guard dropped, a whole guard dropped, an if negated.
// Comments, strings, template literals and regex literals are skipped. Functions are weighted (W below) and at most CAP mutants come from one.
const fs=require('fs'),path=require('path'),{spawn,execFileSync}=require('child_process'),vm=require('vm');
const ROOT=path.resolve(__dirname,'..','..','..'),OUT=process.env.OUT||path.join(__dirname,'out');
const SUITES=(process.env.SUITES||'saves,loot,upgrades,floors,odd,rules').split(',');
const LIMIT={saves:40,loot:40,upgrades:50,floors:60,odd:120,rules:200};// seconds a suite may take on a mutant (about three times its time on two busy cores); over it counts as killed
// at most CAP mutants a function per gen; CAP=n in the environment raises it (pick.js does for rounds from 19 on, once a cap of 4 gave fewer than 80 new)
const CAP=+process.env.CAP||4;
const head=()=>execFileSync('git',['-C',ROOT,'show','HEAD:index.html'],{encoding:'utf8',maxBuffer:1<<26});

// ---- weights by the name of the definition a line belongs to
const W3='step apply doMove useSkill foeTakes heroTakes hurt hitFoe preview flanks skOf cool skRange foeTurn foesAct doze chooseTarget stepToward foeSteps attack tick onGuard fcanHit genItem stow dropLoot openChest newItem equip unequip dropItem wear gear canUse worth migrate okState okItem tidy tidyItems rise freeHex setDown heal liftable stirs pickUp rollUps offer upDiff upVoid upHas endTurn forceRound enemyPhase settle cleanup ended ail ailing cure spring runeHit descend validTarget inRange aimAt useful canStill skillOk burst slain blast endCombat startCombat wake mkFoe intent threat canEnd paths mayRemove pickup spot';
const W15='populate layTraps vis reveal startRun toLobby newState resetHero mendAt heroAt downAt foeAt occupied own canAct idle waiting owners elite foeMv scale elP apMax roomFoes sight vaultChests field trapAt isObj loadState';
const W07='skTxt upTxt upGain intentTxt previewTxt effects listN statTxt itemTxt itemKind heroName log fx foeName theFoe turnsN cap1';
const W02='CL SK UP FO EL ELHP WF GB AF ST LN POOL THEME SLOTS FLAT LVHP IDLE SAVEV';
const WT={};for(const [s,w] of [[W3,3],[W15,1.5],[W07,.7],[W02,.15]])for(const n of s.split(' '))WT[n]=w;

// ---- a small lexer: enough of JavaScript to tell code from comments, strings, templates and regexes
const PUN=['>>>=','===','!==','>>>','<<=','>>=','**=','...','=>','==','!=','<=','>=','&&','||','??','?.','++','--','+=','-=','*=','/=','%=','&=','|=','^=','<<','>>','**'];
const KW=new Set(['return','typeof','case','in','of','new','delete','void','throw','else','do','instanceof']);
function lex(src,a,b){const T=[];let i=a;
  const last=()=>T[T.length-1],reOk=()=>{const p=last();if(!p)return true;if(p.t==='num'||p.t==='str'||p.t==='tpl'||p.t==='re')return false;if(p.t==='id')return KW.has(p.v);return!(p.v===')'||p.v===']'||p.v==='}')};
  // skip a template from its opening backquote; returns the index after the closing one
  const tpl=j=>{j++;while(j<b){const c=src[j];if(c==='\\'){j+=2;continue}if(c==='`')return j+1;if(c==='$'&&src[j+1]==='{'){j=code(j+2);continue}j++}throw new Error('open template at '+j)};
  const str=(j,q)=>{j++;while(j<b){const c=src[j];if(c==='\\'){j+=2;continue}if(c===q)return j+1;if(c==='\n')throw new Error('open string at '+j);j++}throw new Error('open string')};
  // code inside ${...}: up to the brace that closes it
  const code=j=>{let depth=0;while(j<b){const c=src[j];if(c==='`'){j=tpl(j);continue}if(c==='"'||c==="'"){j=str(j,c);continue}if(c==='/'&&src[j+1]==='/'){while(j<b&&src[j]!=='\n')j++;continue}
    if(c==='{')depth++;else if(c==='}'){if(!depth)return j+1;depth--}j++}throw new Error('open ${')};
  while(i<b){const c=src[i];
    if(c===' '||c==='\t'||c==='\n'||c==='\r'){i++;continue}
    if(c==='/'&&src[i+1]==='/'){while(i<b&&src[i]!=='\n')i++;continue}
    if(c==='/'&&src[i+1]==='*'){const e=src.indexOf('*/',i+2);i=e+2;continue}
    if(c==='"'||c==="'"){const e=str(i,c);T.push({t:'str',v:src.slice(i,e),s:i,e});i=e;continue}
    if(c==='`'){const e=tpl(i);T.push({t:'tpl',v:'`',s:i,e});i=e;continue}
    if(c==='/'&&reOk()){let j=i+1,cls=false;while(j<b){const d=src[j];if(d==='\\'){j+=2;continue}if(d==='[')cls=true;else if(d===']')cls=false;else if(d==='/'&&!cls)break;else if(d==='\n')throw new Error('open regex at '+i);j++}j++;while(/[a-z]/i.test(src[j]))j++;T.push({t:'re',v:src.slice(i,j),s:i,e:j});i=j;continue}
    let m=/^(0x[0-9a-fA-F]+|\d*\.?\d+(?:[eE][+-]?\d+)?)/.exec(src.slice(i,i+40));if(m&&/[\d.]/.test(c)&&!(c==='.'&&!/\d/.test(src[i+1]))){T.push({t:'num',v:m[0],s:i,e:i+m[0].length});i+=m[0].length;continue}
    m=/^[A-Za-z_$][\w$]*/.exec(src.slice(i,i+60));if(m){T.push({t:'id',v:m[0],s:i,e:i+m[0].length});i+=m[0].length;continue}
    const p=PUN.find(p=>src.startsWith(p,i))||c;T.push({t:'p',v:p,s:i,e:i+p.length});i+=p.length}
  return T}

// ---- every candidate mutant in the slice
function candidates(src){const a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');if(a<0||b<0)throw new Error('markers');
  const T=lex(src,a,b),lineOf=[],names=[];let ln=1;for(let i=0;i<src.length;i++){lineOf.push(ln);if(src[i]==='\n')ln++}
  // the definition each line belongs to: the last line before it that starts with const, let or function
  const lines=src.split('\n');let cur='';for(let k=0;k<lines.length;k++){const m=/^(?:const|let|function)\s+([A-Za-z_$][\w$]*)/.exec(lines[k]);if(m)cur=m[1];names[k+1]=cur}
  const C=[],add=(s,e,rep,op,why)=>{const line=lineOf[s],fn=names[line];if(!WT[fn])return;C.push({s,e,rep,op,line,fn,orig:src.slice(s,e),why})};
  const match=(k,open,close)=>{let d=0;for(let j=k;j<T.length;j++){if(T[j].v===open)d++;else if(T[j].v===close){d--;if(!d)return j}}return-1};
  for(let k=0;k<T.length;k++){const t=T[k],p=T[k-1],n=T[k+1];
    if(t.t==='p'){
      const flip={'<':'<=','<=':'<','>':'>=','>=':'>','===':'!==','!==':'===','&&':'||','||':'&&'}[t.v];
      if(flip)add(t.s,t.e,flip,t.v==='&&'||t.v==='||'?'logic':t.v.length===3?'eq':'rel',`${t.v} -> ${flip}`)}
    if(t.t==='num'&&/^\d+$/.test(t.v)&&+t.v<=20&&!(n&&n.v===':'&&p&&(p.v==='{'||p.v===','))){const v=+t.v;add(t.s,t.e,String(v+1),'num',`${v} -> ${v+1}`);if(v>0)add(t.s,t.e,String(v-1),'num',`${v} -> ${v-1}`)}
    if(t.t==='id'&&t.v==='Math'&&n&&n.v==='.'&&T[k+2]&&(T[k+2].v==='max'||T[k+2].v==='min')){const o=T[k+2],r=o.v==='max'?'min':'max';add(o.s,o.e,r,'math',`Math.${o.v} -> Math.${r}`)}
    if(t.t==='id'&&t.v==='if'&&n&&n.v==='('){const j=match(k+1,'(',')');if(j<0)continue;const cs=T[k+2].s,ce=T[j-1].e,after=T[j+1];
      add(cs,ce,'!('+src.slice(cs,ce)+')','neg','if negated');
      if(after&&after.v==='return'){add(cs,ce,'false','guard','guard dropped');
        // the top-level || terms of the guard, each dropped on its own
        const terms=[];let d=0,st=k+2;for(let q=k+2;q<j;q++){const v=T[q].v;if(v==='('||v==='['||v==='{')d++;else if(v===')'||v===']'||v==='}')d--;else if(v==='||'&&!d){terms.push([st,q-1]);st=q+1}}terms.push([st,j-1]);
        if(terms.length>1)for(const [x,y] of terms)add(T[x].s,T[y].e,'false','term','guard term dropped: '+src.slice(T[x].s,T[y].e).slice(0,60))}}}
  return C}

function sample(C,N,seed){const R=(s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296})(seed),pool=C.slice(),per={},out=[];
  while(out.length<N&&pool.length){const w=pool.map(c=>per[c.fn]>=CAP?0:WT[c.fn]),sum=w.reduce((a,b)=>a+b,0);if(!sum)break;let r=R()*sum,i=0;while(r>=w[i])r-=w[i++];const c=pool.splice(i,1)[0];per[c.fn]=(per[c.fn]||0)+1;out.push(c)}
  return out.sort((a,b)=>a.s-b.s).map((c,i)=>({id:i+1,...c}))}
const mutated=(src,m)=>src.slice(0,m.s)+m.rep+src.slice(m.e);
const sliceOk=s=>{const a=s.indexOf('// ===== utilities'),b=s.indexOf('// ===== pixel sprites');try{new vm.Script(s.slice(a,b));return true}catch(e){return false}};
const load=()=>JSON.parse(fs.readFileSync(path.join(OUT,'mutants.json'),'utf8'));
const lineTxt=(src,m)=>{const ls=src.lastIndexOf('\n',m.s)+1,le=src.indexOf('\n',m.s);const a=Math.max(ls,m.s-70),b=Math.min(le<0?src.length:le,m.e+70);return src.slice(a,b)};

// ---- running
function suite(wt,name){return new Promise(done=>{const t=Date.now();let out='',late=false;const p=spawn(process.execPath,[path.join(wt,'tests',name+'.js')],{cwd:wt,stdio:['ignore','pipe','pipe'],detached:true});
  const kill=()=>{try{process.kill(-p.pid,'SIGKILL')}catch(e){}},tm=setTimeout(()=>{late=true;kill()},LIMIT[name]*1000);
  for(const s of[p.stdout,p.stderr]){s.setEncoding('utf8');s.on('data',x=>{out+=x;if(out.length>2e5)out=out.slice(-1e5)})}
  p.on('close',c=>{clearTimeout(tm);done({ok:c===0&&!late,late,secs:+((Date.now()-t)/1000).toFixed(1),out})})})}
const why=o=>{const l=o.split('\n').filter(x=>/Error|assert|expected|actual|!==|fail/i.test(x)).slice(0,3).join(' | ');return(l||o.trim().split('\n').slice(-3).join(' | ')).slice(0,400)};
async function runAll(wts){fs.mkdirSync(OUT,{recursive:true});const src=head(),M=load(),file=path.join(OUT,'results.jsonl');
  const done=new Set(fs.existsSync(file)?fs.readFileSync(file,'utf8').split('\n').filter(Boolean).map(l=>JSON.parse(l).id):[]);
  for(const wt of wts){if(path.resolve(wt)===ROOT)throw new Error('refusing to mutate the repo itself');if(!fs.existsSync(path.join(wt,'tests','logic.js')))execFileSync('git',['-C',ROOT,'worktree','add',wt,'HEAD','--detach'],{stdio:'inherit'});fs.writeFileSync(path.join(wt,'index.html'),src)}
  const queue=M.filter(m=>!done.has(m.id)),t0=Date.now();
  const lane=async wt=>{while(queue.length){const m=queue.shift(),s=mutated(src,m),r={id:m.id,fn:m.fn,line:m.line,op:m.op,why:m.why,status:'survived',by:null,secs:0,suites:{}};
    if(s===src||!sliceOk(s)){r.status='invalid'}else{fs.writeFileSync(path.join(wt,'index.html'),s);
      for(const n of SUITES){const o=await suite(wt,n);r.suites[n]=o.secs;r.secs+=o.secs;if(!o.ok){r.status=o.late?'timeout':'killed';r.by=n;r.msg=o.late?'took over '+LIMIT[n]+' s':why(o.out);break}}
      fs.writeFileSync(path.join(wt,'index.html'),src)}
    r.secs=+r.secs.toFixed(1);fs.appendFileSync(file,JSON.stringify(r)+'\n');console.log(`${String(m.id).padStart(3)} ${r.status.padEnd(8)} ${(r.by||'').padEnd(8)} ${String(r.secs).padStart(6)} s  L${m.line} ${m.fn}: ${m.why}`)}};
  await Promise.all(wts.map(lane));
  for(const wt of wts)fs.writeFileSync(path.join(wt,'index.html'),src);
  console.log(`done in ${((Date.now()-t0)/1000).toFixed(0)} s`);report()}
function report(){const M=load(),byId=Object.fromEntries(M.map(m=>[m.id,m])),R=fs.readFileSync(path.join(OUT,'results.jsonl'),'utf8').split('\n').filter(Boolean).map(l=>JSON.parse(l)).sort((a,b)=>a.id-b.id);
  const cnt=k=>R.filter(r=>r.status===k).length,by={};R.filter(r=>r.by).forEach(r=>by[r.by]=(by[r.by]||0)+1);const secs=R.reduce((a,r)=>a+r.secs,0);
  const sum={mutants:R.length,killed:cnt('killed'),timeout:cnt('timeout'),survived:cnt('survived'),invalid:cnt('invalid'),killedBy:by,suiteSecs:+secs.toFixed(0)};
  fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify({summary:sum,results:R.map(r=>({...r,orig:byId[r.id].orig,rep:byId[r.id].rep}))},null,1));
  const md=[`# Mutation sample, ${new Date().toISOString().slice(0,10)}`,'',`${sum.mutants} mutants: ${sum.killed} killed, ${sum.timeout} timeouts, ${sum.survived} survived, ${sum.invalid} invalid. Killed by: ${Object.entries(by).map(([k,v])=>k+' '+v).join(', ')}. Suite time ${sum.suiteSecs} s.`,'',
    '| id | line | function | mutation | result | by | s |','|---|---|---|---|---|---|---|',...R.map(r=>`| ${r.id} | ${r.line} | ${r.fn} | ${r.why.replace(/\|/g,'\\|')} | ${r.status} | ${r.by||''} | ${r.secs} |`)];
  fs.writeFileSync(path.join(OUT,'results.md'),md.join('\n')+'\n');console.log(JSON.stringify(sum))}

const [cmd,x,y]=process.argv.slice(2);
if(cmd==='gen'){const src=head(),C=candidates(src),M=sample(C,+x||100,+y||1);fs.mkdirSync(OUT,{recursive:true});fs.writeFileSync(path.join(OUT,'mutants.json'),JSON.stringify(M,null,1));
  const per={};M.forEach(m=>per[m.fn]=(per[m.fn]||0)+1);const ops={};M.forEach(m=>ops[m.op]=(ops[m.op]||0)+1);
  console.log(`${C.length} candidates, ${M.length} sampled. ops ${JSON.stringify(ops)}\n`+Object.entries(per).map(([k,v])=>k+' '+v).join(', '))}
else if(cmd==='run'){if(!x)throw new Error('name the worktrees');runAll(x.split(','))}
else if(cmd==='show'){const src=head(),m=load().find(m=>m.id===+x);console.log(`#${m.id} L${m.line} ${m.fn} [${m.op}] ${m.why}\n- ${lineTxt(src,m)}\n+ ${lineTxt(mutated(src,m),{s:m.s,e:m.s+m.rep.length})}`)}
else if(cmd==='put'){const src=head();if(path.resolve(y)===ROOT)throw new Error('refusing to mutate the repo itself');fs.writeFileSync(path.join(y,'index.html'),x==='-'?src:mutated(src,load().find(m=>m.id===+x)))}
else if(cmd==='report')report();
else console.log(fs.readFileSync(__filename,'utf8').split('\n').slice(0,12).join('\n'));

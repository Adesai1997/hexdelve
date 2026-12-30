// Build the next round of the mutation sample: the first 80 mutants of a seed that no earlier round tried.
// Usage: node tools/stress/mutate/pick.js <seed> [scratch dir]   (ALL=1 node pick.js - [scratch dir]: every candidate still untried, for the last round)  -> prints {n, seed, mutants} as JSON; write .mutants to <OUT>/mutants.json, then `mutate.js run`.
// Earlier rounds are rebuilt from HEAD's index.html with `mutate.js gen N SEED`, so this is only valid while index.html is unchanged since d91123f.
// After a round, add its [N, seed] to ROUNDS, or [N, seed, cap] when it ran with CAP=cap in the environment (CAP=8 node pick.js 19: with the cap of 4 a seed
// reaches at most 476 mutants, and from seed 19 on fewer than 80 of those are new). Once index.html changes, the candidates change: start over from seed 1 with an empty ROUNDS.
const {execFileSync}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const ROUNDS=[[75,1],[80,2],[90,3],[95,4],[97,5],[102,6],[118,7],[117,8],[150,9],[169,10],[167,11],[180,12],[193,13],[232,14],[269,15],[317,16],[363,17],[451,18],[670,19,8],[758,20,8],[887,21,12],[1004,22,12],[1134,23,16],[1250,24,24],[1523,25,48],[1868,26,96],[99999,1,99999]];
// Round 27 (2026-12-29) was ALL=1, the last 64 candidates; ROUNDS lists it as [99999,1,99999], the whole pool. Every candidate of index.html blob ff84c72 has been tried, so for that file there is nothing left to pick.
const M=path.join(__dirname,'mutate.js'),TMP=process.argv[3]||fs.mkdtempSync(path.join(os.tmpdir(),'pick-'));
const gen=(n,seed,cap=4)=>{const out=path.join(TMP,'g'+seed+'_'+n+(cap===4?'':'_c'+cap));if(!fs.existsSync(path.join(out,'mutants.json')))execFileSync(process.execPath,[M,'gen',String(n),String(seed)],{env:{...process.env,OUT:out,CAP:String(cap)}});return JSON.parse(fs.readFileSync(path.join(out,'mutants.json'),'utf8'))};
const key=m=>m.s+':'+m.e+':'+m.rep,seen=new Set();
for(const [n,seed,cap] of ROUNDS){const fresh=gen(n,seed,cap).filter(m=>!seen.has(key(m)));console.error(`seed ${seed}, gen ${n}: ${fresh.length} new`);fresh.forEach(m=>seen.add(key(m)))}
// ALL=1 builds the last round: every candidate no earlier round tried, however few are left (gen with no cap and no limit draws the whole pool)
if(process.env.ALL){const left=gen(99999,1,99999).filter(m=>!seen.has(key(m)));console.error(`${left.length} left untried; ${seen.size} tried before`);console.log(JSON.stringify({n:0,seed:0,cap:0,all:true,mutants:left.sort((a,b)=>a.s-b.s).map((m,i)=>({...m,id:i+1}))}));process.exit(0)}
if(gen(99999,1,99999).every(m=>seen.has(key(m))))throw new Error('every candidate has been tried: nothing left to pick for this index.html');
const seed=+process.argv[2];if(!seed)throw new Error('name a seed');
// gen N extends the same draw as N grows, so grow N until 80 are new, then step back to the smallest N that gives exactly 80
const cap=+process.env.CAP||4;
// a gen that comes back short has run out of candidates under the cap: stop rather than grow N for ever
let n=80,fresh;for(;;){const all=gen(n,seed,cap);fresh=all.filter(m=>!seen.has(key(m)));if(fresh.length>=80)break;if(all.length<n)throw new Error(`seed ${seed} with a cap of ${cap} reaches only ${fresh.length} new mutants; raise CAP`);n+=80-fresh.length}
while(fresh.length>80){n--;fresh=gen(n,seed,cap).filter(m=>!seen.has(key(m)))}
console.error(`seed ${seed}, gen ${n}, cap ${cap}: ${fresh.length} new; ${seen.size} tried before`);
console.log(JSON.stringify({n,seed,cap,mutants:fresh.sort((a,b)=>a.s-b.s).map((m,i)=>({...m,id:i+1}))}));

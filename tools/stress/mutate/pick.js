// Build the next round of the mutation sample: the first 80 mutants of a seed that no earlier round tried.
// Usage: node tools/stress/mutate/pick.js <seed> [scratch dir]  -> prints {n, seed, mutants} as JSON; write .mutants to <OUT>/mutants.json, then `mutate.js run`.
// Earlier rounds are rebuilt from HEAD's index.html with `mutate.js gen N SEED`, so this is only valid while index.html is unchanged since d91123f.
// After a round, add its [N, seed] to ROUNDS. Once index.html changes, the candidates change: start over from seed 1 with an empty ROUNDS.
const {execFileSync}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const ROUNDS=[[75,1],[80,2],[90,3],[95,4],[97,5],[102,6],[118,7],[117,8],[150,9],[169,10],[167,11],[180,12],[193,13],[232,14],[269,15],[317,16],[363,17],[451,18]];
const M=path.join(__dirname,'mutate.js'),TMP=process.argv[3]||fs.mkdtempSync(path.join(os.tmpdir(),'pick-'));
const gen=(n,seed)=>{const out=path.join(TMP,'g'+seed+'_'+n);if(!fs.existsSync(path.join(out,'mutants.json')))execFileSync(process.execPath,[M,'gen',String(n),String(seed)],{env:{...process.env,OUT:out}});return JSON.parse(fs.readFileSync(path.join(out,'mutants.json'),'utf8'))};
const key=m=>m.s+':'+m.e+':'+m.rep,seen=new Set();
for(const [n,seed] of ROUNDS){const fresh=gen(n,seed).filter(m=>!seen.has(key(m)));console.error(`seed ${seed}, gen ${n}: ${fresh.length} new`);fresh.forEach(m=>seen.add(key(m)))}
const seed=+process.argv[2];if(!seed)throw new Error('name a seed');
// gen N extends the same draw as N grows, so grow N until 80 are new, then step back to the smallest N that gives exactly 80
let n=80,fresh;for(;;){fresh=gen(n,seed).filter(m=>!seen.has(key(m)));if(fresh.length>=80)break;n+=80-fresh.length}
while(fresh.length>80){n--;fresh=gen(n,seed).filter(m=>!seen.has(key(m)))}
console.error(`seed ${seed}, gen ${n}: ${fresh.length} new; ${seen.size} tried before`);
console.log(JSON.stringify({n,seed,mutants:fresh.sort((a,b)=>a.s-b.s).map((m,i)=>({...m,id:i+1}))}));

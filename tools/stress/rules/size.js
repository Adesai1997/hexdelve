// How big does the party document get over whole 6-hero bot runs? The store takes 256 KiB a document. Usage: node size.js [runs, default 30]
const load=require('../load.js'),L=load();process.env.LAPSE=process.env.LAPSE||'0.1';const B=load.bot(L),N=+process.argv[2]||30;let max=0,where='';
for(let s=1;s<=N;s++){B.seedAll(s);const S=L.newState('abcde','p0');const us=['p0','p1','p2','p3','p4','p5'];us.forEach((u,i)=>L.apply(S,u,{t:'add',cls:Object.keys(L.CL)[i%Object.keys(L.CL).length],name:'Hero with a long name '+i}));L.apply(S,'p0',{t:'start'});S.did=Array(20).fill('abcdefg');
  B.play(S,us,6000,(S)=>{const n=Buffer.byteLength(JSON.stringify(S));if(n>max){max=n;where=`seed ${s} floor ${S.floor} log ${S.log.length} fx ${S.fx.length} foes ${S.foes.length} bag ${(S.bag||[]).length}`}});}
console.log('runs',N,'max bytes',max,'of',256*1024,'('+(max/2621.44).toFixed(1)+'%)',where);process.exit(max>256*1024?1:0);

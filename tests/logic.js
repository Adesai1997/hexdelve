// Loads the pure game rules out of index.html (between the "utilities" and "pixel sprites" markers)
const fs=require('fs'),path=require('path'),vm=require('vm');
const src=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');
if(a<0||b<0)throw new Error('rule markers missing from index.html');
const names=['newState','apply','mkHero','CL','SK','FO','live','paths','validTarget','skillOk','cellsWithin','hd','I','W','H','mapOf','canEnd','owners','heroAt','foeAt','vis','scale','getMap','rng','SIGHT','FLOORS','FLAT','SLOTS','RAR','BAG','ST','WF','AF','genItem','itemTxt','worth','canUse','gear','skRange','sight','wear','stow','dropLoot','hitFoe','poison','migrate','okState','loadState'];
const ctx={module:{exports:{}},console};vm.createContext(ctx);
vm.runInContext(src.slice(a,b)+'\nmodule.exports={'+names.map(n=>`${n}:typeof ${n}!=='undefined'?${n}:undefined`).join(',')+'};',ctx);
module.exports=ctx.module.exports;

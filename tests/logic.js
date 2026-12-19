// Loads the pure game rules out of index.html (between the "utilities" and "pixel sprites" markers)
const fs=require('fs'),path=require('path'),vm=require('vm');
const src=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');
if(a<0||b<0)throw new Error('rule markers missing from index.html');
const names=['newState','wake','apply','mkHero','CL','SK','FO','live','paths','validTarget','skillOk','cellsWithin','hd','I','W','H','mapOf','canEnd','owners','heroAt','downAt','mendAt','foeAt','occupied','rise','vis','scale','apMax','getMap','populate','roomFoes','rng','SIGHT','FLOORS','FLAT','SLOTS','RAR','BAG','ST','WF','AF','genItem','itemTxt','itemKind','worth','canUse','gear','skRange','sight','wear','stow','dropLoot','hitFoe','poison','migrate','okState','loadState','enemyPhase','useful','canStill','sees','seenFrom','field','EL','elite','foeName','foeMv','foeTakes','heroTakes','blast','preview','previewTxt','intent','intentTxt','threat','effects','chooseTarget','fcanHit','UP','skOf','cool','skTxt','upTxt','upGain','upDiff','upHas','rollUps','LVHP','THEME','themeOf','POOL','AIL','ail','ailing','cure','layTraps','trapAt','runeDmg','runeHit','aimAt','foeSteps','Math'];
const ctx={module:{exports:{}},console};vm.createContext(ctx);
vm.runInContext(src.slice(a,b)+'\nmodule.exports={'+names.map(n=>`${n}:typeof ${n}!=='undefined'?${n}:undefined`).join(',')+'};',ctx);
module.exports=ctx.module.exports;

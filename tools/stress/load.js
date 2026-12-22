// Shared by the node scripts in this folder. Loads the rules slice of a page into a vm context, like tests/logic.js, and lets a caller wrap top-level function declarations.
// load(): the current page (PAGE in the environment, else index.html of the repo). load('<file>'): that file. load('<git revision>'): index.html of that revision, read with git show, never stored
const fs=require('fs'),path=require('path'),vm=require('vm'),{execFileSync}=require('child_process');
const REPO=path.resolve(__dirname,'..','..');
function source(spec){if(!spec||spec==='new')return fs.readFileSync(process.env.PAGE||path.join(REPO,'index.html'),'utf8');if(fs.existsSync(spec))return fs.readFileSync(spec,'utf8');
  try{return execFileSync('git',['-C',REPO,'show',spec+':index.html'],{encoding:'utf8',maxBuffer:1<<27,stdio:['ignore','pipe','pipe']})}catch(e){throw new Error(`no page for "${spec}": not a file and not a git revision`)}}
const names=['newState','wake','apply','mkHero','CL','SK','FO','live','paths','validTarget','skillOk','cellsWithin','hd','I','W','H','mapOf','canEnd','owners','heroAt','downAt','mendAt','foeAt','occupied','rise','vis','scale','apMax','getMap','populate','roomFoes','rng','SIGHT','FLOORS','FLAT','SLOTS','RAR','BAG','ST','WF','AF','genItem','itemTxt','itemKind','worth','canUse','gear','skRange','sight','wear','stow','dropLoot','hitFoe','poison','migrate','okState','loadState','enemyPhase','useful','canStill','sees','seenFrom','field','EL','elite','foeName','foeMv','foeTakes','heroTakes','blast','preview','previewTxt','intent','intentTxt','threat','effects','chooseTarget','fcanHit','UP','skOf','cool','skTxt','upTxt','upGain','upDiff','upHas','rollUps','LVHP','THEME','themeOf','POOL','AIL','ail','ailing','cure','layTraps','trapAt','runeDmg','runeHit','aimAt','foeSteps','Math','reveal','doze','foesAct','foeTurn','onGuard','nb','waiting'];
function load(spec){const src=source(spec),a=src.indexOf('// ===== utilities'),b=src.indexOf('// ===== pixel sprites');if(a<0||b<0)throw new Error('rule markers missing from the page '+(spec||''));
  const ctx={module:{exports:{}},console};vm.createContext(ctx);
  vm.runInContext(src.slice(a,b)+'\nmodule.exports={'+names.map(n=>`${n}:typeof ${n}!=='undefined'?${n}:undefined`).join(',')+'};',ctx);
  const L=ctx.module.exports;L.ctx=ctx;L.wrap=(name,mk)=>{const o=ctx[name];if(typeof o!=='function')return false;ctx[name]=mk(o);return true};return L}
// The repo's own bot on these rules. LAPSE (share of turns lost to a mistake) is read once, when the bot is first loaded
load.bot=L=>require(path.join(REPO,'tests','bot.js'))(L);
// Where a script writes: OUT in the environment, else out/ next to the script (dir = its __dirname)
load.out=(dir,name)=>{const d=process.env.OUT||path.join(dir,'out');fs.mkdirSync(d,{recursive:true});return name?path.join(d,name):d};
load.REPO=REPO;load.source=source;module.exports=load;

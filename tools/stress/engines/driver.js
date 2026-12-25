// Node's side of the cross-engine check: a worker that speaks JSON lines on stdin/stdout, like worker.py does for the browsers.
// Usage (by cross.py): node driver.js <bundle dir>   The bundle (rules.js, bot.js, opt.json) is written by cross.py, so Node evaluates the very text the pages do.
// Each request {id,fn,args} is answered {id,res} or {id,err}. fn: one of probe.js's jobs.
const fs=require('fs'),path=require('path'),vm=require('vm'),readline=require('readline');
const dir=process.argv[2],HexProbe=require('./probe.js'),opt=JSON.parse(fs.readFileSync(path.join(dir,'opt.json'),'utf8'));
// The rules slice inside a function in a context of its own; the getter reads any top-level name out of it (as the page does)
const ctx=vm.createContext({console});const get=vm.runInContext('(function(){'+fs.readFileSync(path.join(dir,'rules.js'),'utf8')+'\n;return n=>{try{return eval(n)}catch(e){return undefined}}})()',ctx,{filename:'rules.js'});
const L={};for(const n of HexProbe.NAMES)L[n]=get(n);
const m={exports:{}};new Function('module','process','require',fs.readFileSync(path.join(dir,'bot.js'),'utf8'))(m,{env:opt.lapse!=null?{LAPSE:String(opt.lapse)}:{}},require);
const P=HexProbe.make(L,m.exports,{perturb:(opt.perturb||{}).node});
const rl=readline.createInterface({input:process.stdin});
rl.on('line',line=>{let q;try{q=JSON.parse(line);process.stdout.write(JSON.stringify({id:q.id,res:P[q.fn](...q.args)})+'\n')}catch(e){process.stdout.write(JSON.stringify({id:q&&q.id,err:String(e&&e.stack||e)})+'\n')}});

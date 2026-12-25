#!/usr/bin/env python3
# Do the pure rules give byte-identical results in V8 (Node, Chromium), SpiderMonkey (Firefox) and JavaScriptCore (WebKit)?
# Every engine evaluates the same text (the page's rules slice, tests/bot.js with one patch, probe.js) and returns hashes; this script compares them with the first engine (node).
#  1. uidStr: Math.random().toString(36).slice(2,9), the one engine-defined conversion in the rules, for 100000 numbers (32-bit and 53-bit fractions)
#  2. getMap: the 600 maps of tests/floors.js (sha1 against its fingerprint) and --maps more seeds over all floors
#  3. populate: a floor filled with foes, loot, runes, vault and haven for 200 seeds x 3 floors x 6 party sizes
#  4. --runs whole bot runs over party sizes 1,2,3,4,6: the full state as JSON after every action, and in fights every foe card (intent, its words, threat) and damage preview
# On a divergence: the seed, the first differing action, the fields that differ and where the rules handle them. Exit 1 on any divergence, 2 on trouble.
# Usage: python3 tools/stress/engines/cross.py [--engines node,chromium,firefox,webkit] [--runs 40] [--maps 3000] [--no-pops] [--no-view] [--raw-bot] [--selftest ENGINE|--perturb ENGINE]
# Browsers: Chromium from PLAYWRIGHT_BROWSERS_PATH; Firefox and WebKit from PW_OTHER (a folder filled by `PLAYWRIGHT_BROWSERS_PATH=<dir> python3 -m playwright install firefox webkit`), else PLAYWRIGHT_BROWSERS_PATH.
import argparse, hashlib, json, os, pathlib, re, shutil, subprocess, sys, threading, time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = pathlib.Path(os.environ.get('OUT') or HERE / 'out')
SIZES = [1, 2, 3, 4, 6]
SHUFFLE = '.sort(()=>Math.random()-.5)'
# A random comparator gives a different order, and a different number of dice thrown, in each engine's sort: the bot (not the rules) would part ways at its first shuffle.
# So the bot's shuffle becomes one with a consistent comparator: one throw per element, sorted by the throws. --raw-bot keeps the original, to see that happen
FAIR = '.map(v=>[Math.random(),v]).sort((a,b)=>a[0]-b[0]).map(p=>p[1])'


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- the bundle every engine evaluates
def build(args):
    page = pathlib.Path(os.environ.get('PAGE') or REPO / 'index.html')
    src = page.read_text()
    a, b = src.find('// ===== utilities'), src.find('// ===== pixel sprites')
    if a < 0 or b < 0:
        sys.exit('rule markers missing from ' + str(page))
    rules = src[a:b]
    bot = (REPO / 'tests' / 'bot.js').read_text()
    if not args.raw_bot:
        if bot.count(SHUFFLE) != 1:
            sys.exit('tests/bot.js: expected its shuffle "%s" once, found it %d times; update cross.py' % (SHUFFLE, bot.count(SHUFFLE)))
        bot = bot.replace(SHUFFLE, FAIR)
    d = OUT / 'bundle'
    d.mkdir(parents=True, exist_ok=True)
    (d / 'rules.js').write_text(rules)
    (d / 'rules_page.js').write_text('var __get=(function(){' + rules + '\n;return n=>{try{return eval(n)}catch(e){return undefined}}})();\n')
    (d / 'bot.js').write_text(bot)
    shutil.copy(HERE / 'probe.js', d / 'probe.js')
    (d / 'engines.html').write_text('''<!doctype html><meta charset="utf-8"><title>hexdelve engines</title>
<script src="probe.js"></script>
<script src="rules_page.js"></script>
<script>var process={env:(window.__OPT&&window.__OPT.lapse!=null)?{LAPSE:String(window.__OPT.lapse)}:{}};var module={exports:{}};</script>
<script src="bot.js"></script>
<script>window.__L={};for(const n of HexProbe.NAMES)__L[n]=__get(n);window.__P=HexProbe.make(__L,module.exports,{perturb:window.__OPT&&window.__OPT.perturb});window.__ready=true</script>
''')
    perturb = {}
    if args.selftest or args.perturb:
        perturb[args.selftest or args.perturb] = PLANT
    (d / 'opt.json').write_text(json.dumps({'perturb': perturb, 'lapse': os.environ.get('LAPSE')}))
    return d, src


# ---------- one worker per engine, JSON lines both ways
class Engine:
    def __init__(self, name, bundle):
        self.name, self.n = name, 0
        env = dict(os.environ)
        if name == 'node':
            cmd = ['node', str(HERE / 'driver.js'), str(bundle)]
        else:
            if name in ('firefox', 'webkit') and os.environ.get('PW_OTHER'):
                env['PLAYWRIGHT_BROWSERS_PATH'] = os.environ['PW_OTHER']
            cmd = [sys.executable, str(HERE / 'worker.py'), name, str(bundle)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, bufsize=1)

    def call(self, fn, *args):
        self.n += 1
        self.p.stdin.write(json.dumps({'id': self.n, 'fn': fn, 'args': list(args)}) + '\n')
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError(f'{self.name}: the worker ended (see its messages above)')
        r = json.loads(line)
        if 'err' in r:
            raise RuntimeError(f'{self.name} {fn}: {r["err"]}')
        return r['res']

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(20)
        except Exception:
            self.p.kill()


# ---------- the work, the same list for every engine
def floors600():
    return [[s * 4999 + 7, f] for s in range(200) for f in (1, 2, 3)]  # as tests/floors.js


def jobs(args):
    extra = [[(s * 2654435761 + 12345) % 1000000000, f] for s in range(args.maps // 3) for f in (1, 2, 3)]  # spread over the range startRun draws from
    pops = [] if args.no_pops else [[s, f, n] for s in range(1, 201) for f in (1, 2, 3) for n in range(1, 7)]
    runs = [{'n': SIZES[r % 5], 'p': min(SIZES[r % 5], 3), 'k': r // 5, 'seed': args.seed + SIZES[r % 5] * 100000 + r // 5, 'iv': not args.no_view} for r in range(args.runs)]
    return extra, pops, runs


# The self-test plants one flipped tile in one map (floors.js list, item 123) and one hit point off at action 50 of the third run (3 heroes), in one engine only,
PLANT = {'map': [41 * 4999 + 7, 1], 'run': {'seed': None, 'step': 50}, 'view': {'seed': None, 'step': 30}}  # and one damage off in the first fight view from action 30 of the second run


def work(e, args, extra, pops, runs, res):
    t0, r = time.time(), {'name': e.name}
    try:
        r['env'] = e.call('env')
        r['nums'] = e.call('nums', 50000)
        h = hashlib.sha1()
        for i in range(0, 600, 150):
            for d in e.call('maps', floors600()[i:i + 150], True):
                h.update(d.encode())
        r['floors600'] = h.hexdigest()
        r['maps'] = [x for i in range(0, len(extra), 300) for x in e.call('maps', extra[i:i + 300], False)]
        r['pops'] = [x for i in range(0, len(pops), 300) for x in e.call('pops', pops[i:i + 300], False)]
        r['runs'] = []
        for i, spec in enumerate(runs):
            r['runs'].append(e.call('run', spec))
            if (i + 1) % 10 == 0:
                log(f'  {e.name}: {i + 1}/{len(runs)} runs, {time.time() - t0:.0f} s')
    except Exception as x:
        r['trouble'] = str(x)
    r['secs'] = time.time() - t0
    res[e.name] = r
    log(f'  {e.name}: done in {r["secs"]:.0f} s' + (f', TROUBLE {r["trouble"][:300]}' if 'trouble' in r else ''))


# ---------- reading a divergence
def jdiff(a, b, path='', out=None, cap=8):
    out = [] if out is None else out
    if len(out) >= cap:
        return out
    if type(a) != type(b):
        out.append((path, a, b))
    elif isinstance(a, dict):
        for k in list(a) + [k for k in b if k not in a]:
            if k not in a or k not in b:
                out.append((f'{path}.{k}', a.get(k, '<absent>'), b.get(k, '<absent>')))
            else:
                jdiff(a[k], b[k], f'{path}.{k}', out, cap)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((path + '.length', len(a), len(b)))
        for i in range(min(len(a), len(b))):
            jdiff(a[i], b[i], f'{path}[{i}]', out, cap)
    elif a != b:
        out.append((path, a, b))
    return out[:cap]


def short(v):
    s = json.dumps(v)
    return s if len(s) < 90 else s[:87] + '...'


def lines_of(src):
    """Line numbers in the page of the rules that most often stand behind a field"""
    def at(pat):
        m = re.search(pat, src)
        return src.count('\n', 0, m.start()) + 1 if m else '?'
    return {k: at(p) for k, p in {
        'uidStr': r'const uidStr=', 'mkFoe': r'function mkFoe\(', 'mkHero': r'function mkHero\(', 'getMap': r'function getMap\(', 'gen': r'function gen\(',
        'populate': r'function populate\(', 'startRun': r'function startRun\(', 'apply': r'function apply\(', 'enemyPhase': r'function enemyPhase\(',
        'intent': r'function intent\(', 'intentTxt': r'function intentTxt\(', 'threat': r'function threat\(', 'preview': r'function preview\(', 'previewTxt': r'function previewTxt\(',
        'genItem': r'function genItem\(', 'dropLoot': r'function dropLoot\(', 'rng': r'function rng\('}.items()}


def suspect(path, act, L):
    if re.search(r'\.(foes|heroes)\[\d+\]\.id$', path) or re.search(r'\.id$', path):
        return f"a unit or item id: uidStr (index.html:{L['uidStr']}, Math.random().toString(36)), called from mkHero:{L['mkHero']} / mkFoe:{L['mkFoe']}"
    if path.startswith('.seed') or path.startswith('.lseed') or path.startswith('.useed'):
        return f"the run seed: startRun (index.html:{L['startRun']})"
    if path.startswith('.foes') and act and act.get('t') in ('end', 'force'):
        return f"the enemy turn: enemyPhase (index.html:{L['enemyPhase']})"
    if path.startswith('.loot') or path.startswith('.bag'):
        return f"loot: dropLoot:{L['dropLoot']} / genItem:{L['genItem']} (or populate:{L['populate']} on a new floor)"
    return f"the action {act and act.get('t')}: apply (index.html:{L['apply']}) and what it calls"


def compare(res, ref, extra, pops, runs, engines, src, args):
    L = lines_of(src)
    want = re.search(r"maps for 200 seeds.*?digest\('hex'\),'([0-9a-f]{40})'", (REPO / 'tests' / 'floors.js').read_text(), re.S)
    want = want.group(1) if want else None
    bad, found, notes = [], [], []
    R = res[ref]
    for name in res:
        r = res[name]
        if 'trouble' in r:
            bad.append(f'{name}: could not finish: {r["trouble"][:400]}')
            continue
        if want and r['floors600'] != want:
            found.append(('floors600', name, None))
            where = ''
            if name != ref:
                try:
                    ha, hb = engines[ref].call('maps', floors600(), False), engines[name].call('maps', floors600(), False)
                    i = next(i for i, (x, y) in enumerate(zip(ha, hb)) if x != y)
                    k, f = floors600()[i]
                    da, db = engines[ref].call('maps', [[k, f]], True)[0], engines[name].call('maps', [[k, f]], True)[0]
                    where = f'; first getMap({k},{f}), item {i}: ' + '; '.join(f'map{p}: {ref} {short(x)} vs {name} {short(y)}' for p, x, y in jdiff(json.loads(da), json.loads(db), cap=4))
                except Exception as x:
                    where = f'; not located: {x}'
            bad.append(f'{name}: the 600 maps of tests/floors.js hash to {r["floors600"]}, floors.js expects {want} (getMap index.html:{L["getMap"]}, gen:{L["gen"]}){where}')
        if name == ref:
            continue
        # uidStr keeps characters 2..8 of Math.random().toString(36): those must agree. The full text may differ (engine-defined past the shortest digits): a note only
        nd = [i for i, (x, y) in enumerate(zip(R['nums'], r['nums'])) if x[2:9] != y[2:9]]
        if nd:
            i = nd[0]
            found.append(('ids', name, i))
            bad.append(f'{name}: uidStr text (index.html:{L["uidStr"]}, Math.random().toString(36).slice(2,9)) differs for {len(nd)} of {len(R["nums"])} numbers, '
                       f'first #{i}: {ref} {R["nums"][i]!r} vs {name} {r["nums"][i]!r}')
        full = [i for i, (x, y) in enumerate(zip(R['nums'], r['nums'])) if x != y]
        if full:
            i = full[0]
            notes.append(f'{name}: the full base 36 text differs from {ref} for {len(full)} of {len(R["nums"])} numbers past the digits uidStr keeps '
                         f'(first #{i}: {R["nums"][i]!r} vs {r["nums"][i]!r}); harmless while uidStr keeps 7 digits')
        md = [i for i, (x, y) in enumerate(zip(R['maps'], r['maps'])) if x != y]
        if md:
            k, f = extra[md[0]]
            found.append(('map', name, (k, f)))
            bad.append(f'{name}: {len(md)} of {len(extra)} more maps differ, first getMap({k},{f}) (getMap index.html:{L["getMap"]}, gen:{L["gen"]})')
        pd = [i for i, (x, y) in enumerate(zip(R['pops'], r['pops'])) if x != y]
        if pd:
            s, f, n = pops[pd[0]]
            bad.append(f'{name}: {len(pd)} of {len(pops)} populated floors differ, first seed {s}, floor {f}, {n} heroes (populate index.html:{L["populate"]})')
            found.append(('pop', name, (s, f, n)))
        for spec, a, b in zip(runs, R['runs'], r['runs']):
            k = next((i for i, (x, y) in enumerate(zip(a['hs'], b['hs'])) if x != y), None)
            kv = next((i for i, (x, y) in enumerate(zip(a['vs'], b['vs'])) if x != y), None)
            if k is None and kv is None and (a['steps'], a['res'], a['end']) == (b['steps'], b['res'], b['end']):
                continue
            first = min(x for x in (k, kv, min(a['steps'], b['steps'])) if x is not None)
            found.append(('view' if k is None or (kv is not None and kv < k) else 'run', name, (spec['seed'], first + 1)))
            bad.append(run_detail(spec, a, b, first, k, kv, ref, name, engines, L))
    return bad, found, notes


def run_detail(spec, a, b, i, k, kv, ref, name, engines, L):
    head = f"{name}: run seed {spec['seed']} ({spec['n']} heroes, {spec['p']} players) parts from {ref} at action {i + 1}"
    acts = (a['acts'][i] if i < len(a['acts']) else '<none>', b['acts'][i] if i < len(b['acts']) else '<none>')
    head += f": {ref} played {acts[0]!r}, {name} {acts[1]!r}" if acts[0] != acts[1] else f": {acts[0]}"
    if k is None and kv is None:
        return head + f"; ends: {ref} {a['res']} after {a['steps']}, {name} {b['res']} after {b['steps']} ({a['err'] or b['err']})"
    try:
        da, db = engines[ref].call('run', dict(spec, stop=i + 1)), engines[name].call('run', dict(spec, stop=i + 1))
    except Exception as x:
        return head + f'; no detail: {x}'
    out = [head]
    if da.get('missing') or db.get('missing'):
        return head + '; one engine never reached that action'
    if da['before'] != db['before']:
        out.append('   the states before it differ too (a hash collision earlier?)')
    act = da['a']
    if da['before'] == db['before'] and acts[0] != acts[1]:
        out.append('   same state, different action: the bot chose differently (the harness, not the rules; does its shuffle still use a consistent comparator?)')
    if k is not None and k <= (kv if kv is not None else k):
        for p, x, y in jdiff(json.loads(da['after']), json.loads(db['after'])):
            out.append(f'   state{p}: {ref} {short(x)} vs {name} {short(y)}  <- {suspect(p, act, L)}')
    else:
        for p, x, y in jdiff(json.loads(da['view'] or '[]'), json.loads(db['view'] or '[]')):
            out.append(f"   fight view{p}: {ref} {short(x)} vs {name} {short(y)}  <- foe card / preview: intent:{L['intent']} intentTxt:{L['intentTxt']} threat:{L['threat']} preview:{L['preview']} previewTxt:{L['previewTxt']}")
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--engines', default='node,chromium,firefox,webkit')
    ap.add_argument('--runs', type=int, default=40)
    ap.add_argument('--maps', type=int, default=3000, help='maps beyond the 600 of floors.js')
    ap.add_argument('--seed', type=int, default=20261224)
    ap.add_argument('--no-pops', action='store_true')
    ap.add_argument('--no-view', action='store_true', help='do not hash foe cards and previews')
    ap.add_argument('--raw-bot', action='store_true', help="keep tests/bot.js's random-comparator shuffle")
    ap.add_argument('--par', type=int, default=2, help='engines working at once')
    ap.add_argument('--perturb', help='flip one tile, one hit point and one damage in a fight view in this engine (to see a divergence caught)')
    ap.add_argument('--selftest', help='as --perturb, and pass only if all three plants are reported where they were made')
    args = ap.parse_args()
    names = args.engines.split(',')
    for x in (args.perturb, args.selftest):
        if x and x not in names[1:]:
            sys.exit('--perturb/--selftest names an engine other than the first (the reference) in --engines')
    if args.selftest and args.runs < 3:
        sys.exit('--selftest needs --runs 3 or more (the plant is in the third run)')
    PLANT['run']['seed'] = args.seed + 3 * 100000
    PLANT['view']['seed'] = args.seed + 2 * 100000
    t0 = time.time()
    bundle, src = build(args)
    extra, pops, runs = jobs(args)
    log(f'cross-engine: {", ".join(names)}; {600 + len(extra)} maps, {len(pops)} populated floors, {len(runs)} runs; bundle in {bundle}')
    engines = {n: Engine(n, bundle) for n in names}
    res, gate = {}, threading.Semaphore(args.par)

    def go(n):
        with gate:
            work(engines[n], args, extra, pops, runs, res)
    th = [threading.Thread(target=go, args=(n,)) for n in names]
    [t.start() for t in th]
    [t.join() for t in th]
    bad, found, notes = compare(res, names[0], extra, pops, runs, engines, src, args)
    for e in engines.values():
        e.close()
    print('engine      version                                             maps  floors  runs  actions  views   secs')
    for n in names:
        r = res[n]
        if 'trouble' in r:
            print(f'{n:<11} TROUBLE')
            continue
        acts = sum(x.get('steps', 0) for x in r['runs'])
        views = sum(1 for x in r['runs'] for v in x.get('vs', []) if not v.endswith(':0'))
        ver = (r['env'].get('browser') or r['env']['ua'])[:50]
        print(f'{n:<11} {ver:<50} {600 + len(r["maps"]):>6} {len(r["pops"]):>7} {len(r["runs"]):>5} {acts:>8} {views:>6} {r["secs"]:>6.0f}')
    out = {n: {k: v for k, v in res[n].items() if k != 'runs'} | {'runs': [{k: v for k, v in x.items() if k != 'acts'} for x in res[n].get('runs', [])]} for n in res}
    (OUT / 'report.json').write_text(json.dumps({'args': vars(args), 'divergences': bad, 'results': out}))
    ok_runs = {(x['res']) for r in res.values() for x in r.get('runs', [])}
    print(f'run endings: {sorted(ok_runs)}; total {time.time() - t0:.0f} s; report in {OUT / "report.json"}')
    trouble = any('trouble' in r for r in res.values())
    for x in notes:
        print('note: ' + x)
    if args.selftest:
        e = args.selftest
        got_map = any(f[0] == 'floors600' and f[1] == e for f in found)
        got_run = any(f[0] == 'run' and f[1] == e and f[2] == (PLANT['run']['seed'], PLANT['run']['step']) for f in found)
        got_view = any(f[0] == 'view' and f[1] == e and f[2][0] == PLANT['view']['seed'] and f[2][1] >= PLANT['view']['step'] for f in found)
        others = [f for f in found if f[1] != e or f[0] not in ('floors600', 'run', 'view') or (f[0] == 'run' and f[2] != (PLANT['run']['seed'], PLANT['run']['step']))
                  or (f[0] == 'view' and f[2][0] != PLANT['view']['seed'])]
        for b in bad:
            print('  ' + b.replace('\n', '\n  '))
        if got_map and got_run and got_view and not others and not trouble:
            print(f'SELFTEST PASS: the flipped tile (map {PLANT["map"]}) and the hit point (run seed {PLANT["run"]["seed"]}, action {PLANT["run"]["step"]}) and the foe card or preview (run seed {PLANT["view"]["seed"]}) planted in {e} were all reported, nothing else')
            sys.exit(0)
        print(f'SELFTEST FAIL: map caught {got_map}, run caught {got_run}, view caught {got_view}, other findings {len(others)}, trouble {trouble}')
        sys.exit(1)
    if bad:
        print(f'VERDICT: DIVERGENT ({len(bad)} findings)')
        for b in bad:
            print('  ' + b.replace('\n', '\n  '))
        sys.exit(1)
    if trouble:
        print('VERDICT: UNKNOWN, an engine could not finish')
        sys.exit(2)
    print(f'VERDICT: IDENTICAL in {", ".join(names)}: uidStr text of 100000 numbers, {600 + len(extra)} maps (floors.js fingerprint matches), {len(pops)} populated floors, '
          f'{len(runs)} runs action by action' + ('' if args.no_view else ' with foe cards and previews'))


if __name__ == '__main__':
    main()

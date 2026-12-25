# A browser's side of the cross-engine check: opens the page cross.py built (rules, patched bot, probe.js) in one Playwright engine and answers
# JSON-line requests {id,fn,args} on stdin with {id,res} or {id,err} on stdout, as driver.js does for Node.
# Usage (by cross.py): python3 worker.py <chromium|firefox|webkit> <bundle dir>   PLAYWRIGHT_BROWSERS_PATH must point at the folder holding that browser.
import json, pathlib, sys
from playwright.sync_api import sync_playwright

engine, bundle = sys.argv[1], pathlib.Path(sys.argv[2])
opt = json.loads((bundle / 'opt.json').read_text())
with sync_playwright() as pw:
    browser = getattr(pw, engine).launch()
    page = browser.new_page()
    page.on('console', lambda m: print(f'[{engine} console] {m.text}', file=sys.stderr))
    page.on('pageerror', lambda e: print(f'[{engine} pageerror] {e}', file=sys.stderr))
    page.add_init_script('window.__OPT=' + json.dumps({'perturb': (opt.get('perturb') or {}).get(engine), 'lapse': opt.get('lapse')}))
    page.goto((bundle / 'engines.html').as_uri())
    page.wait_for_function('window.__ready===true', timeout=60000)
    for line in sys.stdin:
        q = json.loads(line)
        try:
            res = page.evaluate('([f,a])=>__P[f](...a)', [q['fn'], q['args']])
            if q['fn'] == 'env':
                res['browser'] = f'{engine} {browser.version}'
            out = {'id': q['id'], 'res': res}
        except Exception as e:  # an exception thrown in the page comes back as an error answer
            out = {'id': q['id'], 'err': str(e)[:2000]}
        sys.stdout.write(json.dumps(out) + '\n')
        sys.stdout.flush()
    browser.close()

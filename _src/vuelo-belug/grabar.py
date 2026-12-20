import sys, base64, time
from playwright.sync_api import sync_playwright
q, outdir, frames = sys.argv[1], sys.argv[2], sys.argv[3]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--no-proxy-server', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 400, 'height': 300})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto('http://127.0.0.1:8124/index.html?' + q); pg.wait_for_function('window.ready === true', timeout=60000)
    rng = range(*[int(x) for x in frames.split(':')]) if ':' in frames else [int(x) for x in frames.split(',')]
    t = time.time()
    for k in rng:
        d = pg.evaluate(f'window.frame({k})')
        open(f'{outdir}/f{k:04d}.jpg', 'wb').write(base64.b64decode(d.split(',')[1]))
    print('s/frame', round((time.time() - t) / len(rng), 2), errs[:5]); b.close()

"""Genera la web publicada a partir de la plantilla (lux_tpl.html) y los datos (data.json).
Uso: python3 build.py <carpeta_del_repo>
Cada proyecto tiene su propia URL (/proyectos/<slug> y /en/projects/<slug>) con su título, descripción y texto indexable;
la plantilla es la misma aplicación que la vista previa, en modo de rutas por URL."""
import json, sys, re, hashlib, html, datetime, pathlib, subprocess, tempfile
HERE = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1])
BASE = 'https://ormendiguchia.vercel.app'
NAME = 'Óscar Ramón Mendiguchía'
DATAS = json.load(open(HERE / 'data.json'))   # {'es': {...}, 'en': {...}}
tpl = (HERE / 'lux_tpl.html').read_text()

def ver(path):
    f = OUT / path.lstrip('/')
    return hashlib.md5(f.read_bytes()).hexdigest()[:8] if f.exists() else 'x'
def web(n):
    # WebP cuando existe junto al JPG: mismo encuadre, un tercio menos de peso
    w = re.sub(r'\.jpe?g$', '.webp', n)
    return w if w != n and (OUT / 'img' / w).exists() else n
def web_path(src):
    d, n = src.lstrip('/').rsplit('/', 1)
    return d + '/' + (web(n) if d == 'img' else n)
def asset_url(path):
    return '%s?v=%s' % (path, ver(path))
def assets(s):
    # rutas absolutas y versión en cada archivo, porque /img y /models se cachean un año
    s = re.sub(r"/assets/vendor/([\w.-]+\.(?:js|woff2))(?!\?)", lambda m: asset_url('/assets/vendor/' + m.group(1)), s)
    s = s.replace("const PATHS = false;", "const PATHS = true;").replace("const IMG = s => 'img/' + s;", "const IMG = s => '/img/' + s;")
    s = re.sub(r"IMG\('([^']+)'\)", lambda m: "'%s'" % asset_url('/img/' + web(m.group(1))), s)
    s = re.sub(r"(['\"])(?:/)?models/([\w-]+)\.glb(?:\.wasm)?\1", lambda m: "%s/models/%s.glb?v=%s%s" % (m.group(1), m.group(2), ver('/models/%s.glb' % m.group(2)), m.group(1)), s)
    s = re.sub(r"(['\"])(?:/)?img/([\w.-]+)\1", lambda m: "%s%s%s" % (m.group(1), asset_url('/img/' + web(m.group(2))), m.group(1)), s)
    return s
tpl = tpl.replace('/*__ANCHOS__*/{}', json.dumps(json.load(open(HERE / 'anchos.json')), ensure_ascii=False) if (HERE / 'anchos.json').exists() else '{}')
tpl = tpl.replace('/*__SM__*/{}', json.dumps(json.load(open(HERE / 'imagenes-moviles.json'))))
SM = json.load(open(HERE / 'imagenes-moviles.json'))
data_js = assets(json.dumps(DATAS, ensure_ascii=False))
body = assets(tpl.replace('/*__DATA__*/', data_js))
# HTML de cada página renderizado con Node, con las mismas funciones que el navegador: el contenido existe sin JavaScript
with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as _t:
    _t.write(body.replace('const PATHS = false;', 'const PATHS = true;'))
_r = subprocess.run(['node', str(HERE / 'ssr.js'), _t.name], capture_output=True, encoding="utf-8")
if _r.returncode: sys.exit(_r.stderr)
SSR = json.loads(_r.stdout)
pathlib.Path(_t.name).unlink()
# datos y código van en un archivo aparte, común a todas las páginas y en caché; el HTML ya trae el contenido
_i = body.index('<script>\nconst DATAS ='); _j = body.index('</script>', _i)
(OUT / 'assets' / 'app.js').write_text(body[_i + len('<script>\n'):_j], encoding='utf-8')
body = body[:_i] + '<script defer src="%s"></script>' % asset_url('/assets/app.js') + body[_j + len('</script>'):]
# la plantilla trae su propia cabecera mínima: se separa del cuerpo
body = re.sub(r'^\s*<meta charset="utf-8">\s*<title>.*?</title>\s*<meta name="claude:viewport-fit-sides"[^>]*>\s*', '', body, flags=re.S)
person = {"@context": "https://schema.org", "@type": "Person", "@id": BASE + "/#persona", "name": NAME, "givenName": "Óscar", "familyName": "Ramón Mendiguchía",
          "alternateName": ["Mendi", "Ó. Ramón Mendiguchía"], "jobTitle": "Ingeniero de producto",
          "description": "Estudiante de 4.º de Ingeniería en Diseño Industrial y Desarrollo de Producto (UVa). Diseño industrial, DFM, tolerancias y prototipado.",
          "url": BASE + "/", "image": BASE + "/og-portada.png",
          "affiliation": {"@type": "CollegeOrUniversity", "name": "Universidad de Valladolid", "url": "https://www.uva.es"},
          "knowsAbout": ["Diseño industrial", "Desarrollo de producto", "DFM", "GD&T", "Tolerancias", "Prototipado", "CATIA V5", "Fusion 360", "Impresión 3D"],
          "sameAs": ["https://www.linkedin.com/in/oramonmendiguchia", "https://www.youtube.com/@MendiMekanik"]}
site = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": BASE + "/", "inLanguage": "en", "author": {"@id": BASE + "/#persona"}}
E = lambda s: html.escape(str(s), quote=True)
# cada página enlaza su equivalente en el otro idioma
def urls_of(lang, slug=None):
    # inglés por defecto en la raíz; español en /es y /proyectos/<slug>
    if slug: return f"/proyectos/{slug}" if lang == 'es' else f"/projects/{slug}"
    return '/es' if lang == 'es' else '/'
def head(lang, title, desc, path, alt, image, ld, pre=''):
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="theme-color" content="#ECEDEE">
<link rel="canonical" href="{BASE}{path}">
<link rel="alternate" hreflang="es" href="{BASE}{alt['es']}">
<link rel="alternate" hreflang="en" href="{BASE}{alt['en']}">
<link rel="alternate" hreflang="x-default" href="{BASE}{alt['en']}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="{'es_ES' if lang == 'es' else 'en_GB'}">
<meta property="og:image" content="{image}">
<meta property="og:image:secure_url" content="{image}">
<meta property="og:image:alt" content="{E(title)}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="google-site-verification" content="4uTWSXBqHokK83WS0hxgulw6_TuUM_2P6R0Kl9rAQEQ">
<link rel="icon" href="/assets/favicon.svg">
<link rel="preload" as="font" type="font/woff2" crossorigin href="{asset_url('/assets/vendor/archivo.woff2')}">
{pre}
<style>.seo{{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}}</style>
{''.join('<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False) for x in ld)}
</head>
<body>
"""
ROLE = {'es': 'Ingeniero de producto', 'en': 'Product engineer'}
def seo_text(lang, p=None):
    # texto para buscadores y lectores de pantalla; oculto a la vista para que no aparezca un instante antes de la portada
    d = DATAS[lang]
    if p is None:
        items = ''.join(f'<li><a href="{urls_of(lang, q["slug"])}">{E(q["name"])}</a>: {E(q["tagline"])}</li>' for q in d['projects'])
        inner = f'<h1>{NAME} · {ROLE[lang]}</h1><ul>{items}</ul>'
    else:
        txt = ''.join(f'<h2>{E(b["title"])}</h2>' + ''.join(f'<p>{E(t)}</p>' for t in b.get('body') or []) + ''.join(f'<p>{E(k)}: {E(v)}</p>' for k, v in b.get('specs') or []) for b in p['blocks'] if b['type'] == 'text')
        inner = f'<h1>{E(p["name"])}</h1><p>{E(p["tagline"])}</p>{txt}'
    return f'<div class="seo">{inner}</div>'
def page(lang, path, alt, title, desc, image, ld, p=None):
    key = p['slug'] if p else 'home'
    b = body.replace('<main id="app" data-first></main>', f'<main id="app" data-first data-ssr="{key}:{lang}">{SSR[lang][key]}</main>')
    if lang == 'es':   # cabecera ya en español antes de que arranque la aplicación
        for x, y in (('>Projects</a>', '>Proyectos</a>'), ('>About</a>', '>Sobre mí</a>'), ('>Contact</a>', '>Contacto</a>'),
                     ('hreflang="es" lang="es" aria-label="ES · Versión en español">ES</a>', 'hreflang="en" lang="en" aria-label="EN · English version">EN</a>'),
                     ('aria-label="Header"', 'aria-label="Cabecera"'), ('<nav aria-label="Main">', '<nav aria-label="Principal">')):
            b = b.replace(x, y, 1)
    pre = ''
    if p:
        h = p.get('hero') or p['cover']
        src = asset_url("/" + web_path(h["src"])); v = SM.get(web_path(h["src"]))
        ss = f' imagesrcset="{asset_url("/" + v[1])} 800w, {src} {v[0]}w" imagesizes="100vw"' if v else ''
        pre += f'<link rel="preload" as="image" href="{src}"{ss} fetchpriority="high">\n'
        # el visor y su modelo se piden con el primer gesto o al acercarse (autoMount)
    return head(lang, title, desc, path, alt, image, ld, pre) + b + '\n</body>\n</html>\n'
DESC = {'es': 'Diez proyectos de producto: bocetos, planos acotados, modelos 3D, prototipos y lo que hubo que cambiar por el camino.',
        'en': 'Ten product projects: sketches, dimensioned drawings, 3D models, prototypes and what had to change along the way.'}
og = f"{BASE}/og-portada.png?v={ver('/og-portada.png')}"
urls = []
(OUT / 'proyectos').mkdir(exist_ok=True); (OUT / 'projects').mkdir(exist_ok=True); (OUT / 'es').mkdir(exist_ok=True)
for lang in ('en', 'es'):
    alt = {l: urls_of(l) for l in ('es', 'en')}
    st = dict(site, url=BASE + urls_of(lang), inLanguage=lang)
    out = OUT / ('index.html' if lang == 'en' else 'es/index.html')
    out.write_text(page(lang, urls_of(lang), alt, f'{NAME} · {ROLE[lang]}', DESC[lang], og, [person, st]))
    urls.append(urls_of(lang))
    for p in DATAS[lang]['projects']:
        short = p['name'].split(' · ')[0]
        img = BASE + '/' + p['cover']['src'].lstrip('/')
        path = urls_of(lang, p['slug']); alt = {l: urls_of(l, p['slug']) for l in ('es', 'en')}
        ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": p['name'], "description": p['tagline'], "image": img, "inLanguage": lang,
               "url": BASE + path, "creator": {"@id": BASE + "/#persona"}}]
        f = OUT / ('proyectos' if lang == 'es' else 'projects') / f"{p['slug']}.html"
        f.write_text(page(lang, path, alt, ' · '.join(x for x in (short, p.get('seoT'), NAME) if x), p.get('seoD') or p['tagline'], img, ld, p))
        urls.append(path)
(OUT / '404.html').write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Page not found · {NAME}</title><link rel="icon" href="/assets/favicon.svg">
<style>@font-face{{font-family:Archivo;font-weight:400 800;font-stretch:100% 125%;src:url('{asset_url('/assets/vendor/archivo.woff2')}') format('woff2')}}
body{{margin:0;min-height:100svh;display:flex;flex-direction:column;justify-content:center;gap:32px;padding:24px;box-sizing:border-box;background:#ECEDEE;color:#0B0C0D;font:18px/1.5 Archivo,system-ui,sans-serif}}
main{{width:min(100%,1180px);margin:0 auto}}h1{{font-size:min(14vw,150px);font-stretch:125%;font-weight:800;letter-spacing:-.045em;line-height:.9;margin:0 0 24px}}
a{{display:inline-block;margin:16px 12px 0 0;padding:13px 24px;border-radius:999px;background:#0B0C0D;color:#ECEDEE;text-decoration:none;font-weight:600}}a:focus-visible{{outline:3px solid #FF4D1A;outline-offset:4px}}</style></head>
<body><main><h1>404</h1><p>This page does not exist. <span lang="es">Esta página no existe.</span></p><a href="/#proyectos">See projects</a><a href="/es#proyectos" lang="es">Ver proyectos</a></main></body></html>
""", encoding='utf-8')
today = datetime.date.today().isoformat()
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'<url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod></url>\n' for u in urls) + '</urlset>\n')
print('ok', len(urls), 'páginas')
# lo que ninguna página usa (JPG con su WebP, modelos sueltos) sigue en el repo pero no se despliega:
# Vercel guarda una copia entera de la web por cada push
used = '\n'.join(f.read_text(errors='ignore') for f in OUT.rglob('*') if f.suffix in ('.html', '.js', '.css', '.xml', '.json')
                 and f.relative_to(OUT).parts[0] not in ('_src', '.git', '.vercel', 'node_modules'))
skip = sorted(str(f.relative_to(OUT)) for d in ('img', 'models') for f in (OUT / d).rglob('*')
              if f.is_file() and f.name not in used)
(OUT / '.vercelignore').write_text('_src\nREADME.md\n# generado por _src/build.py: archivos que ninguna página usa\n' + ''.join(f'/{s}\n' for s in skip))
print(len(skip), 'archivos sin uso fuera del despliegue')

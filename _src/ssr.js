// Renderiza en el servidor el HTML de cada página con las mismas funciones que usa el navegador,
// para que el contenido exista sin JavaScript. Uso: node ssr.js <html_con_datos> → JSON {lang: {home, slug: html}}
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[2], 'utf8');
const js = src.slice(src.indexOf('const DATAS ='), src.lastIndexOf('</script>'));
const dummy = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () {} : dummy, apply: () => dummy, construct: () => dummy, set: () => true });
const ctx = { document: dummy, localStorage: dummy, history: dummy, getComputedStyle: dummy, matchMedia: () => ({ matches: false }), location: { pathname: '/', hash: '' },
  addEventListener() {}, removeEventListener() {}, ResizeObserver: class { observe() {} }, requestAnimationFrame() {}, performance: { now: () => 0 },
  innerWidth: 1440, innerHeight: 900, scrollY: 0, scrollTo() {}, scrollBy() {}, setTimeout() {}, clearTimeout() {}, console };
ctx.window = ctx; ctx.customElements = { get: () => true };
vm.createContext(ctx);
vm.runInContext(js + `
;globalThis.__R = { lang: l => { LANG = l; P = DATAS[l].projects; }, home: () => home(), project: s => project(P.find(p => p.slug === s)), slugs: () => P.map(p => p.slug) };`, ctx);
const R = ctx.__R, out = {};
for (const l of ['en', 'es']) { R.lang(l); out[l] = { home: R.home() }; for (const s of R.slugs()) out[l][s] = R.project(s); }
process.stdout.write(JSON.stringify(out));

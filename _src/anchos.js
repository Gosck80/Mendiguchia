// Los titulares de la portada van fijos en HEROK (lux_tpl.html).
// Mide en Chrome el ancho (en em) de cada línea de titular con la fuente real → anchos.json.
// Solo hace falta al cambiar un título: sin su medida, la web lo ajusta con JavaScript como antes.
// Uso: node _src/anchos.js   (necesita playwright-core y CHROME_PATH)
const fs = require('fs'), path = require('path'), { chromium } = require('playwright-core');
const D = JSON.parse(fs.readFileSync(path.join(__dirname, 'data.json'))), set = new Set();
const lines = (txt, n) => { const w = txt.split(' '); if (w.length === 1) return [txt]; const k = Math.ceil(w.length / n), o = []; for (let i = 0; i < w.length; i += k) o.push(w.slice(i, i + k).join(' ')); return o; };
for (const l in D) for (const p of D[l].projects) { const nm = p.name.split(' · ')[0]; lines(nm, nm.split(' ').length > 1 ? 2 : 1).forEach(x => set.add(x)); }
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME_PATH, args: ['--no-sandbox'] }), pg = await b.newPage();
  const font = fs.readFileSync(path.join(__dirname, '../assets/vendor/archivo.woff2')).toString('base64');
  await pg.setContent(`<style>@font-face{font-family:A;font-weight:400 800;font-stretch:100% 125%;src:url(data:font/woff2;base64,${font})}span{font:800 200px A;font-stretch:125%;letter-spacing:-.045em;text-transform:uppercase;white-space:nowrap;display:inline-block}</style><body></body>`);
  const r = await pg.evaluate(async ls => { const o = {}; const mk = l => { const s = document.createElement('span'); s.textContent = l; document.body.append(s); return s; };
    mk('A'); await document.fonts.load('800 200px A'); await document.fonts.ready;
    for (const l of ls) o[l] = +(mk(l).offsetWidth / 200).toFixed(3); return o; }, [...set]);
  fs.writeFileSync(path.join(__dirname, 'anchos.json'), JSON.stringify(r, null, 1)); console.log(r); await b.close();
})();

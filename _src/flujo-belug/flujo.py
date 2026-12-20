# Esquema ilustrativo (no calculado) del flujo alrededor del perfil lateral de BeluG-04, morro recto.
# Salida: SVG con 8 líneas de corriente, punto de remanso, estela y marcas numeradas; las notas van en HTML.
import json, sys, numpy as np
O = np.array(json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'outline.json')))
k9 = np.ones(9) / 9; O = np.stack([np.convolve(np.r_[O[-4:, i], O[:, i], O[:4, i]], k9, 'valid') for i in (0, 1)], 1)
W, H, LEN, CX, CY = 1600, 640, 540, 640, 320
X = CX + LEN * O[:, 0]; Y = CY - LEN * O[:, 1]
iN, iT = X.argmin(), X.argmax()
NX, NY = X[iN], Y[iN]; TX, TY = X[iT], Y[iT]
C0 = NY                                   # línea divisoria: llega al punto de remanso
xs = np.arange(-60, W + 61, 4.0)
# cadenas superior e inferior entre morro y cola, interpoladas en xs
idx = np.r_[iN:len(X), 0:iN] if iN > iT else np.r_[iN:iT + 1]
ring = np.roll(np.arange(len(X)), -iN); kT = int(np.where(ring == iT)[0][0])
A, B = ring[:kT + 1], np.r_[ring[kT:], ring[0]]
ca, cb = (A, B) if Y[A].mean() < Y[B].mean() else (B, A)      # superior: y menor
def chain(c):
    c = c[np.argsort(X[c])]; return lambda x: np.where((x >= X[c][0]) & (x <= X[c][-1]), np.interp(x, X[c], Y[c]), np.nan)
yt, yb = chain(ca), chain(cb)
inb = (xs >= NX) & (xs <= TX)
up = np.where(inb, np.nan_to_num(C0 - yt(xs), nan=0), 0).clip(0)
lo = np.where(inb, np.nan_to_num(yb(xs) - C0, nan=0), 0).clip(0)
def envelope(a, sf, sb):
    out = np.zeros_like(a)
    for i in range(len(xs)):
        dx = xs - xs[i]
        out[i] = (a * np.where(dx > 0, np.exp(-(dx / sf) ** 2), np.exp(-(dx / sb) ** 2))).max()
    return out
g = np.exp(-(np.arange(-20, 21) * 4 / 30.0) ** 2); g /= g.sum()
du, dl = [np.convolve(np.pad(envelope(a, 46, 210), 20, mode='edge'), g, 'valid') for a in (up, lo)]
offs = [6, 40, 84, 140]
paths = []
for side, d in ((-1, du), (1, dl)):
    surf = C0 + side * (up if side < 0 else lo)
    for j, o in enumerate(offs):
        y = C0 + side * (o + 1.06 * d * np.exp(-(o - 6) / 170))
        gap = side * (y - surf); body = (up + lo) > 0
        assert gap[body].min() > 6, (side, o, gap[body].min())
        paths.append((j, ' '.join(f'{x:.0f},{v:.1f}' for x, v in zip(xs[::2], y[::2]))))
# estela: zona separada detrás de la cola, se cierra aguas abajo
sx, L = TX - 50, 330
yl0u = C0 - (offs[0] + 1.06 * du); yl0l = C0 + (offs[0] + 1.06 * dl)
ww = (xs >= sx) & (xs <= sx + L); t = (xs[ww] - sx) / L
tap = np.where(t < 0.25, 1, np.cos((t - 0.25) / 0.75 * np.pi / 2) ** 1.4)
mid = (yl0u[ww] + yl0l[ww]) / 2
wu = mid + (yl0u[ww] + 5 - mid) * tap; wl = mid + (yl0l[ww] - 5 - mid) * tap
yU, yL = wu[8], wl[8]
wedge = ''.join(f'<polyline class="w ws" points="{" ".join(f"{x:.0f},{y:.1f}" for x, y in zip(xs[ww], v))}"/>' for v in (wu, wl))
wake = 'M' + ' L'.join(f'{x:.0f},{y:.1f}' for x, y in zip(np.r_[xs[ww], xs[ww][::-1]], np.r_[wu, wl[::-1]])) + 'Z'

def eddy(cx, cy, r, cw):
    s = 1 if cw else -1
    return (f'<path class="e" d="M{cx+r:.0f},{cy:.0f} A{r},{r*0.7:.0f} 0 1 {1 if cw else 0} {cx-r:.0f},{cy:.0f} '
            f'A{r*0.8:.0f},{r*0.55:.0f} 0 0 {1 if cw else 0} {cx+r*0.5:.0f},{cy+s*r*0.2:.0f}"/>')
eddies = eddy(TX + 45, TY - 22, 20, True) + eddy(TX + 45, TY + 22, 20, False)
# marcas numeradas (x, y del objeto, x, y del número)
iS = np.argmin(np.abs(xs - 600))
shoulder = (600, C0 - du[iS] - 0)
step = (X[np.argmin(np.where((X < 420) & (Y > C0 + 15), X + 0 * Y, 1e9))], 0)
mk = [
    (NX, NY, NX - 70, NY - 70),                        # 1 remanso
    (600, (C0 - up[iS] + yl0u[iS]) / 2, 560, 110),        # 2 flujo acelerado
    (*[float(v) for v in (lambda m: (X[m], Y[m]))(np.argmax(np.where((X < 420) & (Y > C0 + 18) & (Y < C0 + 45), X, -1)))], 320, 470),                             # 3 escalón bajo el morro
    (TX - 28, float(yt(np.array([TX - 28.]))[0]), TX - 10, 160),                  # 4 desprendimiento
    (TX + 150, float(mid[np.argmin(np.abs(xs[ww] - TX - 150))]), TX + 230, 470),                    # 5 estela
]
marks = ''
for n, (ax, ay, bx, by) in enumerate(mk, 1):
    marks += (f'<line class="k" x1="{ax:.0f}" y1="{ay:.0f}" x2="{bx:.0f}" y2="{by:.0f}"/>'
              f'<circle class="d" cx="{ax:.0f}" cy="{ay:.0f}" r="4"/>'
              f'<circle class="n" cx="{bx:.0f}" cy="{by:.0f}" r="15"/>'
              f'<text x="{bx:.0f}" y="{by+5:.0f}">{n}</text>')
body = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in zip(X, Y)) + 'Z'
lines = ''.join(f'<polyline class="b b{j}" points="{p}"/><polyline class="l l{j}" style="animation-delay:-{(k * 0.37) % 2.4:.2f}s" points="{p}"/>' for k, (j, p) in enumerate(paths))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">
<style>
.b{{fill:none;stroke:#EEEFF0;stroke-width:1.4;opacity:.2}}.b0{{stroke:#FF4D1A;opacity:.5}}
.l{{fill:none;stroke:#EEEFF0;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:80 560;animation:f 2.4s linear infinite}}
.l0{{stroke:#FF4D1A}}
.wf{{fill:#FF4D1A;fill-opacity:.09}}.ws{{fill:none;stroke:#FF4D1A;stroke-opacity:.5;stroke-width:1.2;stroke-dasharray:5 6}}
.e{{fill:none;stroke:#FF4D1A;stroke-opacity:.6;stroke-width:1.4}}
.k{{stroke:#9EA5AD;stroke-width:1}}.d{{fill:#FF4D1A}}.n{{fill:#0B0C0D;stroke:#9EA5AD;stroke-width:1.2}}
text{{fill:#EEEFF0;font:600 15px system-ui,-apple-system,Segoe UI,Roboto,sans-serif;text-anchor:middle}}
@keyframes f{{from{{stroke-dashoffset:640}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.l{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" fill="#0B0C0D"/>
<path class="w wf" d="{wake}"/>{wedge}{eddies}
{lines}
<line x1="{NX-60:.0f}" y1="{NY:.0f}" x2="{NX-2:.0f}" y2="{NY:.0f}" stroke="#FF4D1A" stroke-width="1.4"/>
<path d="{body}" fill="#ECEDEE"/>
{marks}
</svg>'''
open(sys.argv[2] if len(sys.argv) > 2 else '../../img/belug-flujo.svg', 'w').write(svg)
print(len(svg), json.dumps([[round(b / W * 100, 1), round(c / H * 100, 1)] for _, _, b, c in mk]))

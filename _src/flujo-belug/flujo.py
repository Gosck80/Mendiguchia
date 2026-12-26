"""Flujo alrededor del cabezal de BeluG-04 en planta, morro a la izquierda.
Líneas de corriente calculadas con flujo potencial 2D (paneles de fuentes sobre el contorno de planta.py). La estela no sale del cálculo:
se supone la separación en SEP de la cuerda y se cierra aguas abajo. Uso: python3 flujo.py <planta.json> <salida.svg>"""
import json, sys, numpy as np
G = json.load(open(sys.argv[1])); O = np.array(G['cabezal'])
W, H, LEN, CX, CY, SEP, LW = 1600, 640, 500, 610, 320, .93, 330
K = LEN / np.ptp(O[:, 0]); x0 = (O[:, 0].min() + O[:, 0].max()) / 2
tr = lambda P: np.stack([CX + K * (np.asarray(P)[:, 0] - x0), CY - K * np.asarray(P)[:, 1]], 1)
B = tr(O); xN, xT = B[:, 0].min(), B[:, 0].max(); sup = B[B[:, 1] <= CY]; sup = sup[np.argsort(sup[:, 0])]
semi = lambda x: np.interp(x, sup[:, 0], CY - sup[:, 1])                          # semianchura del cabezal
# cuerpo equivalente: cabezal hasta la separación y estela que se cierra en LW
xs_ = xN + SEP * (xT - xN); xe = xs_ + LW; h0 = semi(xs_)
def media(x):
    t = np.clip((x - xs_) / LW, 0, 1); return np.where(x <= xs_, semi(x), h0 * np.cos(t * np.pi / 2) ** 1.4)
a = np.linspace(0, np.pi, 241); xc = (xN + xe) / 2 - (xe - xN) / 2 * np.cos(a); yc = media(xc); yc[[0, -1]] = 0
N = np.r_[np.c_[xc, CY - yc], np.c_[xc, CY + yc][-2:0:-1]]; N2 = np.roll(N, -1, 0)   # nodos y paneles
M, d = (N + N2) / 2, N2 - N; L = np.linalg.norm(d, axis=1); tg = d / L[:, None]; nn = np.stack([tg[:, 1], -tg[:, 0]], 1)
def vel(P):                                                                      # velocidad que induce cada panel de intensidad 1
    r = P[:, None] - N[None]; s = (r * tg).sum(2); n = (r * nn).sum(2); s2 = s - L
    u = np.log((s ** 2 + n ** 2) / (s2 ** 2 + n ** 2)) / (4 * np.pi); w = (np.arctan2(n, s2) - np.arctan2(n, s)) / (2 * np.pi)
    return u[..., None] * tg + w[..., None] * nn
A = (vel(M) * nn[:, None]).sum(2); np.fill_diagonal(A, .5)
q = np.linalg.solve(A, -nn[:, 0]); V = lambda P: (vel(P) * q[None, :, None]).sum(1) + [1, 0]
vt = (V(M + nn * .5) * tg).sum(1); Cp = 1 - vt ** 2; cab = M[:, 0] < xs_
print('residuo', np.abs((V(M + nn * 1e-6) * nn).sum(1)).max().round(3), 'Cp morro', Cp[cab].max().round(2), 'mínimo en x/c', ((M[cab][Cp[cab].argmin(), 0] - xN) / (xT - xN)).round(2))
def lineas(ys, h=3.):                                                            # Runge-Kutta 4 por longitud de arco, todas a la vez
    p = np.stack([np.full(len(ys), -60.), np.array(ys, float)], 1); T = [p]; f = lambda p: (lambda v: v / np.linalg.norm(v, axis=1)[:, None])(V(p))
    for _ in range(900):
        k1 = f(p); k2 = f(p + h / 2 * k1); k3 = f(p + h / 2 * k2); k4 = f(p + h * k3); p = p + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6; T.append(p)
        if p[:, 0].min() > W + 60: break
    T = np.array(T); X = np.arange(-60, W + 61, 4.); return X, [np.interp(X, T[:, k, 0], T[:, k, 1]) for k in range(len(ys))]
X, R = lineas([CY - o for o in (15, 48, 92, 150)]); paths, holg = [], []
for s in (-1, 1):                                                                # la planta es simétrica: se calcula una mitad
    for j, r in enumerate(R):
        Y = r if s < 0 else 2 * CY - r; e = (X >= xN) & (X <= xe); holg.append((s * (Y[e] - CY) - media(X[e])).min())
        paths.append((j, ' '.join(f'{x:.0f},{y:.1f}' for x, y in zip(X[::2], Y[::2])), X, Y))
print('holgura mínima línea-cuerpo (px)', np.round(holg, 1)); assert min(holg) > 1.5
xw = np.linspace(xs_, xe, 60); hw = media(xw)
wake = 'M' + ' L'.join(f'{x:.0f},{y:.1f}' for x, y in np.r_[np.c_[xw, CY - hw], np.c_[xw, CY + hw][::-1]]) + 'Z'
wedge = ''.join('<polyline class="w ws" points="' + ' '.join(f'{x:.0f},{CY + s * h:.1f}' for x, h in zip(xw, hw)) + '"/>' for s in (-1, 1))
def eddy(cx, cy, r, cw):
    s = 1 if cw else -1
    return (f'<path class="e" d="M{cx+r:.0f},{cy:.0f} A{r},{r*0.7:.0f} 0 1 {1 if cw else 0} {cx-r:.0f},{cy:.0f} '
            f'A{r*0.8:.0f},{r*0.55:.0f} 0 0 {1 if cw else 0} {cx+r*0.5:.0f},{cy+s*r*0.2:.0f}"/>')
eddies = eddy(xT + 34, CY - h0 * .36, 16, True) + eddy(xT + 34, CY + h0 * .36, 16, False)
iM = M[cab][Cp[cab].argmin()]; xh = iM[0]; Lh = paths[0]; yh = np.interp(xh, Lh[2], Lh[3]); x4 = xN + .72 * (xT - xN)
bz = tr([[-9 + 113.7 * .47, -139.5 * .47]])[0]                                   # brazo trasero, a media raíz
mk = [(xN, CY, 300, 582), (xh, (yh + CY - semi(xh)) / 2, 315, 60), (bz[0], bz[1], bz[0] + 110, 585), (x4, CY - semi(x4), 900, 60), (xT + 130, CY + 8, 1235, 565)]
marks = ''.join(f'<line class="k" x1="{ax:.0f}" y1="{ay:.0f}" x2="{bx:.0f}" y2="{by:.0f}"/><circle class="d" cx="{ax:.0f}" cy="{ay:.0f}" r="4"/><circle class="n" cx="{bx:.0f}" cy="{by:.0f}" r="15"/><text x="{bx:.0f}" y="{by + 5:.0f}">{n}</text>' for n, (ax, ay, bx, by) in enumerate(mk, 1))
z = lambda P: 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in P) + 'Z'
arms = ''.join(f'<path class="a" d="{z(tr(b))}"/>' for b in G['brazos'])
lines = ''.join(f'<polyline class="b b{j}" points="{p}"/><polyline class="l l{j}" style="animation-delay:-{(k * 0.37) % 2.4:.2f}s" points="{p}"/>' for k, (j, p, _, _) in enumerate(paths))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">
<style>
.b{{fill:none;stroke:#EEEFF0;stroke-width:1.4;opacity:.2}}.b0{{stroke:#FF4D1A;opacity:.5}}
.l{{fill:none;stroke:#EEEFF0;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:80 560;animation:f 2.4s linear infinite}}
.l0{{stroke:#FF4D1A}}
.wf{{fill:#FF4D1A;fill-opacity:.09}}.ws{{fill:none;stroke:#FF4D1A;stroke-opacity:.5;stroke-width:1.2;stroke-dasharray:5 6}}
.a{{fill:#1D2023}}
.e{{fill:none;stroke:#FF4D1A;stroke-opacity:.6;stroke-width:1.4}}
.k{{stroke:#9EA5AD;stroke-width:1}}.d{{fill:#FF4D1A}}.n{{fill:#0B0C0D;stroke:#9EA5AD;stroke-width:1.2}}
text{{fill:#EEEFF0;font:600 15px system-ui,-apple-system,Segoe UI,Roboto,sans-serif;text-anchor:middle}}
@keyframes f{{from{{stroke-dashoffset:640}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.l{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" fill="#0B0C0D"/>
{arms}
<path class="w wf" d="{wake}"/>{wedge}{eddies}
{lines}
<line x1="{xN-60:.0f}" y1="{CY}" x2="{xN-2:.0f}" y2="{CY}" stroke="#FF4D1A" stroke-width="1.4"/>
<path d="{z(B)}" fill="#ECEDEE"/>
{marks}
</svg>'''
open(sys.argv[2], 'w').write(svg)
print(len(svg), json.dumps([[round(b / W * 100, 1), round(c / H * 100, 1)] for _, _, b, c in mk]))

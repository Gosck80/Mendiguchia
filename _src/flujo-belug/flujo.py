# Esquema ilustrativo (no calculado): 8 líneas de corriente que rodean el perfil lateral de BeluG-04
import json, numpy as np
O = np.array(json.load(open('outline.json')))
k7 = np.ones(9) / 9; O = np.stack([np.convolve(np.r_[O[-4:, i], O[:, i], O[:4, i]], k7, 'valid') for i in (0, 1)], 1)   # suaviza las ranuras de la luz
W, H, LEN, CX, CY, PITCH = 1600, 640, 540, 640, 320, np.radians(8)
c, s = np.cos(PITCH), np.sin(PITCH)
# morro (x<0) a la izquierda; morro abajo: en SVG y crece hacia abajo
X = CX + LEN * (c * O[:, 0] - s * O[:, 1]); Y = CY - LEN * (s * O[:, 0] + c * O[:, 1])
xs = np.arange(-60, W + 61, 4.0)
up = np.full(xs.shape, np.nan); lo = np.full(xs.shape, np.nan)
for i, x in enumerate(xs):
    m = np.abs(X - x) < 3
    if m.any(): up[i] = CY - Y[m].min(); lo[i] = Y[m].max() - CY
up = np.nan_to_num(up, nan=0).clip(0); lo = np.nan_to_num(lo, nan=0).clip(0)
def smooth(a, sig_front, sig_back):
    # aguas arriba la línea se aparta antes; aguas abajo vuelve más despacio (estela)
    out = np.zeros_like(a)
    for i in range(len(xs)):
        dx = xs - xs[i]
        k = np.where(dx > 0, np.exp(-(dx / sig_front) ** 2), np.exp(-(dx / sig_back) ** 2))   # dx>0: superficie por delante
        out[i] = (a * k).max()
    return out
g = np.exp(-(np.arange(-30, 31) * 4 / 45.0) ** 2); g /= g.sum()
du, dl = [np.convolve(np.pad(smooth(a, 80, 170), 30, mode='edge'), g, 'valid') for a in (up, lo)]
offs = [24, 70, 120, 175]
paths = []
for side, d in ((-1, du), (1, dl)):
    for j, o in enumerate(offs):
        y = CY + side * (o + 1.12 * d * np.exp(-(o - 24) / 150))
        # comprobación: nunca dentro del cuerpo
        surf = CY + side * (up if side < 0 else lo)
        gap = side * (y - surf); assert gap[(up + lo) > 0].min() > 8, (side, o, gap.min())
        pts = ' '.join(f'{x:.0f},{v:.1f}' for x, v in zip(xs[::3], y[::3]))
        paths.append((j, pts))
body = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in zip(X, Y)) + 'Z'
lines = ''.join(f'<polyline class="b b{j}" points="{p}"/><polyline class="l l{j}" style="animation-delay:-{(k * 0.37) % 2.4:.2f}s" points="{p}"/>' for k, (j, p) in enumerate(paths))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">
<style>
.b{{fill:none;stroke:#EEEFF0;stroke-width:1.5;opacity:.22}}.b0{{stroke:#FF4D1A;opacity:.45}}
.l{{fill:none;stroke:#EEEFF0;stroke-width:2.4;stroke-linecap:round;stroke-dasharray:90 600;animation:f 2.4s linear infinite}}
.l0{{stroke:#FF4D1A}}
@keyframes f{{from{{stroke-dashoffset:690}}to{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.l{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" fill="#0B0C0D"/>
{lines}
<path d="{body}" fill="#ECEDEE"/>
</svg>'''
open('/home/user/mendiguchia/img/belug-flujo.svg', 'w').write(svg); print(len(svg))

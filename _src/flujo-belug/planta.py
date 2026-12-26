"""Contorno en planta de BeluG-04 a partir de las mallas del STEP, para flujo.py.
Uso: python3 planta.py <carpeta con los .pkl de mallas.py> <planta.json>. Morro a la izquierda (-x), en mm: cabezal y silueta de brazos y soportes."""
import sys, pickle, json, numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
D, OUT = sys.argv[1:3]
P = np.vstack([r[2][:, :2] for f in ('superior', 'inferior', 'anillo') for r in pickle.load(open(f'{D}/{f}.pkl', 'rb'))])
P = np.vstack([P, P * [1, -1]]); h = P[ConvexHull(P).vertices]                       # planta simétrica y convexa
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([h, h[:1]]), axis=0), axis=1))]; t = np.linspace(0, s[-1], 241)[:-1]
c = np.stack([np.interp(t, s, np.r_[h[:, k], h[0, k]]) for k in (0, 1)], 1)
br = []
for r in pickle.load(open(f'{D}/conj.pkl', 'rb')):
    if r[0].split('/')[-1].startswith(('Brazo_mitad', 'Soporte_motor', 'Motor', 'Base|')):
        T = r[2][:, :2][r[3]]; u, w = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; a = np.abs(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]); br.append(unary_union([Polygon(x).buffer(.05) for x in T[a > .02]]))
b = unary_union(br).buffer(.4).simplify(.25); b = b if isinstance(b, MultiPolygon) else MultiPolygon([b])
json.dump({'cabezal': c.round(2).tolist(), 'brazos': [np.round(g.exterior.coords, 1).tolist() for g in b.geoms if g.area > 50]}, open(OUT, 'w'))
print('cabezal', np.ptp(c, 0).round(1), 'siluetas', len(b.geoms))

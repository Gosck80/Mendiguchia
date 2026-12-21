# Contorno ordenado de la sección del cuerpo (plano de simetría), en coordenadas normalizadas
import numpy as np, json
S = np.load('segs.npy')
P = [tuple(np.round(s[:2], 6)) for s in S] + [tuple(np.round(s[2:], 6)) for s in S]
segs = [(tuple(np.round(s[:2], 6)), tuple(np.round(s[2:], 6))) for s in S]
from collections import defaultdict
adj = defaultdict(list)
for a, b in segs: adj[a].append(b); adj[b].append(a)
# recorrer el lazo más largo
best = []
seen = set()
for st in list(adj):
    if st in seen: continue
    loop = [st]; prev = None; cur = st
    while True:
        seen.add(cur); nx = [p for p in adj[cur] if p != prev and p not in loop[-3:-1]]
        if not nx: break
        prev, cur = cur, nx[0]
        if cur == st or cur in seen: break
        loop.append(cur)
    if len(loop) > len(best): best = loop
L = np.array(best); print(len(L), 'de', len(adj))
x0, x1 = L[:, 0].min(), L[:, 0].max(); cy = (L[:, 1].min() + L[:, 1].max()) / 2
n = (L - [(x0 + x1) / 2, cy]) / (x1 - x0)       # longitud 1, centrado
json.dump(n[::2].round(4).tolist(), open('outline.json', 'w')); print(n[:, 1].min(), n[:, 1].max())

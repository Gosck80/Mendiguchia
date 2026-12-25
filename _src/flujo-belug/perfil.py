"""Contorno lateral de BeluG-04 (cabezal, base y cápsula frontal) a partir de las mallas del STEP, para flujo.py.
Uso: python3 perfil.py <carpeta con los .pkl> <outline.json>. Envolvente superior e inferior en la franja central (|y| < 14 mm)."""
import sys, pickle, json, numpy as np
D, OUT = sys.argv[1:3]
T = [v[f].reshape(-1, 3, 3) for f_ in ('superior', 'inferior', 'anillo') for _, _, v, f in pickle.load(open(f'{D}/{f_}.pkl', 'rb'))]
T += [v[f].reshape(-1, 3, 3) for p, _, v, f in pickle.load(open(f'{D}/conj.pkl', 'rb')) if p.split('/')[-1].startswith(('Base|', 'Capsula'))]
T = np.concatenate(T); w = np.linspace(0, 1, 9)
B = np.array([(1 - np.sqrt(a), np.sqrt(a) * (1 - b), np.sqrt(a) * b) for a in w for b in w])   # muestreo de cada triángulo
P = np.einsum('kj,njl->nkl', B, T).reshape(-1, 3); P = P[np.abs(P[:, 1]) < 14]
x0, x1 = P[:, 0].min(), P[:, 0].max(); xs = x0 + (x1 - x0) * (1 - np.cos(np.linspace(0, np.pi, 131))) / 2
i = np.clip(np.searchsorted(xs, P[:, 0]) - 1, 0, 129); top = np.full(130, -1e9); bot = np.full(130, 1e9)
np.maximum.at(top, i, P[:, 2]); np.minimum.at(bot, i, P[:, 2]); xc = (xs[1:] + xs[:-1]) / 2
k = np.array([1, 2, 3, 2, 1]) / 9; s = lambda a: np.convolve(np.pad(a, 2, mode='edge'), k, 'valid')
top, bot = s(top), s(bot); ok = top > bot
o = np.r_[np.c_[xc, bot][ok], np.c_[xc, top][ok][::-1]]
cy = (o[:, 1].min() + o[:, 1].max()) / 2; n = (o - [(x0 + x1) / 2, cy]) / (x1 - x0)
json.dump(n.round(4).tolist(), open(OUT, 'w')); print(len(n), 'puntos')

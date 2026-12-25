"""Hélice propia de 6" y ópticas de BeluG-04, en mm y en los ejes del STEP (avance = -x, z arriba).
Pala, buje y perfiles ópticos: los de la escena de renders del proyecto BeluG. El buje y el interior de las ópticas son detalle simulado, no CAD.
La placa y el cuerpo de las cámaras son volúmenes simples: patrón de tornillos 21 x 12,5 del STEP y microcámara de 14 x 14."""
import math, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator as PC
RT, PA, CM, ZP, HB = 76.5, 66.04, 15.5, 3.45, 7.2
_b = CubicSpline((.03, .15, .28, .43, .6, .8, 1.), (.47, .61, .845, 1., .955, .80, .66))
_tc = PC((.03, .1, .2, .35, .5, .75, 1.), (.34, .27, .19, .13, .105, .088, .085))
_kb = PC((.03, .08, .15, .22, .3, 1.), (.20, .40, .74, .95, 1., 1.))
_fl = PC((0., .35, .6, .8, 1.), (0., .0, -.5, -1.6, -4.0))
tip = lambda x: max(0., 1 - (max(0, x - .60) / .4015) ** 2.5) ** .5
raiz = lambda x: math.exp(-(max(x - .05, 0) / .045) ** 2)
cuerda = lambda x: float(_b(x) * tip(x)) / 1.0065 + .12 * raiz(x)
beta = lambda x: math.atan(PA / (2 * math.pi * x * RT)) * float(_kb(x))
def espesor(x):
    k = 1 if x > .6 else max(0, (x - .2) / .4) ** 2
    e = float(np.hypot(float(_tc(x)) * (cuerda(x) - .12 * raiz(x)) * CM, .75 * math.sqrt(.09 * cuerda(x) * CM) * k))
    return e if x > .6 else e + 1.35 * raiz(x)
def perfil(n, ep=.5):
    def g(th):
        u = (1 - np.cos(th)) / 2; return np.sin(th) / 2 * ((1 - u) + ep + .55 * u * (1 - u))
    k = .12 / (g(np.linspace(0, 2 * np.pi, 400)).max() * 2); th = np.pi + np.linspace(0, 2 * np.pi, n, endpoint=False); u = (1 - np.cos(th)) / 2
    return np.c_[(.46 - u) * 10, (k * g(th) + .035 * np.sin(th) ** 2) * 10]
def seccion(x, uv):
    y, z, b = uv[:, 0] * cuerda(x) * CM / 10, uv[:, 1] * espesor(x) / 1.2, beta(x)
    return np.c_[np.full(len(y), x * RT), y * math.cos(b) - z * math.sin(b) + float(_fl(x)), y * math.sin(b) + z * math.cos(b) + ZP]
def fuera(V, F):                                            # caras hacia fuera
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return F if np.einsum('ij,ij->', a, np.cross(b, c)) > 0 else F[:, ::-1]
def junta(*ms):
    V, F, n = [], [], 0
    for v, f in ms: V.append(v); F.append(f + n); n += len(v)
    return np.vstack(V), np.vstack(F)
def pala(n=32):
    P = [seccion(x, perfil(n)) for x in np.r_[np.linspace(.055, .95, 34), np.linspace(.96, .995, 7), .999]]; m = len(P)
    V = np.vstack(P + [P[0].mean(0), P[-1].mean(0)]); i = np.arange(n); j = (i + 1) % n; F = []
    for k in range(m - 1): F += [np.c_[k * n + i, k * n + j, (k + 1) * n + j], np.c_[k * n + i, (k + 1) * n + j, (k + 1) * n + i]]
    F += [np.c_[j, i, np.full(n, m * n)], np.c_[(m - 1) * n + i, (m - 1) * n + j, np.full(n, m * n + 1)]]
    F = np.vstack(F); return V, fuera(V - V.mean(0), F)
def giro(pr, n=48, cx=0., cy=0.):                           # revolución de un perfil (r, z) cerrado alrededor de z
    pr = np.array(pr, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); m = len(pr)
    V = np.vstack([np.c_[r * np.cos(a) + cx, r * np.sin(a) + cy, np.full(n, z)] for r, z in pr]); i = np.arange(n); j = (i + 1) % n; F = []
    for k in range(m): q = (k + 1) % m; F += [np.c_[k * n + i, k * n + j, q * n + j], np.c_[k * n + i, q * n + j, q * n + i]]
    F = np.vstack(F); return V, fuera(V - V.mean(0), F)
def caja(a, b):
    a, b = np.array(a, float), np.array(b, float); V = np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]); return V, fuera(V - V.mean(0), F)
def helice(s):
    """Devuelve (palas y buje, tornillos) con el origen en el eje, sobre la cara de apoyo. s = 1 o -1 según el sentido de giro."""
    v, f = pala(); a = np.linspace(0, np.pi / 2, 5)
    sup = [(5.5 + 1.1 * math.cos(t), HB - 1.1 + 1.1 * math.sin(t)) for t in a]
    V, F = junta((v, f), (v * [-1, -1, 1], f), giro([(.85, 0), (6.3, 0), (6.6, .3)] + sup + [(.85, HB)], 56))
    T = junta(*[giro([(.55, HB - .3), (1.05, HB - .3), (1.05, HB + .12), (.55, HB + .12)], 32, x, y) for x, y in ((2.5, 0), (-2.5, 0), (0, 3), (0, -3))])
    return ((V, F), T) if s > 0 else ((V * [1, -1, 1], F[:, ::-1]), (T[0] * [1, -1, 1], T[1][:, ::-1]))
def optica(R, Rb):
    """Barril y lentes en ejes locales, mirando a -z."""
    pr = [(Rb, 4.), (Rb, .15), (Rb - .12, 0), (R + .35, 0), (R + .22, .12), (R + .12, .45)]; r, z = pr[-1]
    for _ in range(7): pr += [(r, z + .30), (r - .24, z + .30)]; r -= .24; z += .30
    pr += [(r, 4.)]
    def casquete(q, fl, e, z0):
        t = np.linspace(1, 0, 9); ex = [(max(q * u, .01), z0 - fl * (1 - u * u)) for u in t]; return giro(ex + [(.01, z0 + e), (q, z0 + e)])
    return giro(pr), junta(casquete(R + .08, R * .26, .55, .42), casquete(R * .62, R * .18, .4, 1.75))
def camara_mapeo():
    b, l = optica(3.0, 4.6); d = np.array([-16.3, 0, -18.8])
    asiento = giro([(9.4, -18.3), (7.4, -18.3), (7.2, -17.2), (4.7, -17.2), (4.7, -14), (5.6, -14), (5.6, -16.6), (9.4, -16.6)], 56, -16.3)
    return {'negro': junta((b[0] + d, b[1]), caja((-22.3, -6, -16), (-10.3, 6, -12.75))), 'lente': (l[0] + d, l[1]), 'placa': caja((-25.8, -12.5, -12.77), (-1.9, 12.5, -11.66)), 'asiento': asiento}
def cristal(): return giro([(.01, -20.45), (7.95, -20.45), (7.95, -19.45), (.01, -19.45)], 56, -16.3)
def camara_frontal():
    b, l = optica(3.3, 4.7); c = giro([(6.9, 2.8), (6.9, 2.2), (4.8, 2.2), (4.8, 8), (5.6, 8), (5.6, 2.8)]); d = np.array([-58.3, 0, -10.])
    r = lambda m: (np.c_[m[0][:, 2], m[0][:, 1], -m[0][:, 0]] + d, m[1])                       # giro de +90 grados en y
    # el aro del render (r 6,9) invade la cápsula del STEP: aquí se deja solo el cuerpo que cabe en el hueco de 14,4 mm
    return {'negro': junta(r(b), r(giro([(3.2, 4), (4.7, 4), (4.7, 8), (3.2, 8)])), caja((-51, -7, -17), (-40.8, 7, -3))), 'lente': r(l)}
def tornillo(V, n=48):
    """Tornillo ISO 4762 limpio en el sitio del que trae el STEP (V son sus vértices): eje, sentido y largo salen de la malla."""
    c = V.mean(0); ax = np.linalg.svd(V - c, full_matrices=False)[2][0]; h = (V - c) @ ax; r = np.linalg.norm(V - c - h[:, None] * ax, axis=1)
    if r[h > h.max() - .3].max() < r[h < h.min() + .3].max(): ax, h = -ax, -h                   # la cabeza, hacia +eje
    L = np.ptp(h); m3 = r.max() > 2.3; d, dk, k, s, t = (3, 5.5, 3, 2.5, 1.3) if m3 else (2, 3.8, 2, 1.5, 1.)
    lado = np.cross(ax, [.3, .5, .8]); lado /= np.linalg.norm(lado); otro = np.cross(ax, lado)
    cab = h > h.max() - k * .9; q = V[cab] - c; cu = [(np.max(q @ e) + np.min(q @ e)) / 2 for e in (lado, otro)]      # centro real de la cabeza
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); hexa = s / 2 / np.cos((a + np.pi / 6) % (np.pi / 3) - np.pi / 6)
    u = np.ones(n); f, T = .12 * d, h.max()
    anillos = [(u * .01, T - L), (u * (d / 2 - f), T - L), (u * d / 2, T - L + f), (u * d / 2, T - k), (u * dk / 2, T - k), (u * dk / 2, T - f), (u * (dk / 2 - f), T), (hexa, T), (hexa, T - t), (u * .01, T - t - s * .25)]
    P = np.vstack([c + np.outer(R * np.cos(a) + cu[0], lado) + np.outer(R * np.sin(a) + cu[1], otro) + z * ax for R, z in anillos]); i = np.arange(n); j = (i + 1) % n; F = []
    for g in range(len(anillos) - 1): F += [np.c_[g * n + i, g * n + j, (g + 1) * n + j], np.c_[g * n + i, (g + 1) * n + j, (g + 1) * n + i]]
    F = np.vstack(F); return P, fuera(P - P.mean(0), F)

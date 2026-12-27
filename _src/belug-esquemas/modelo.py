"""Monta models/belug.glb a partir de las mallas del STEP (listas [nombre, color, V, F, N] en mm, eje z hacia arriba).
Uso: python3 modelo.py <carpeta con v7.pkl, el conjunto v7 pasado por mallas.py> <salida.glb>
Fuera del modelo a propósito: insertos, arandelas, espumas y la tornillería de la Raspberry Pi, que no viene en el STEP.
Los tornillos ISO 4762 se regeneran con helice_y_camaras.tornillo(); la distribución interior es una propuesta."""
import sys, pickle, json, struct, pathlib, numpy as np, trimesh
import helice_y_camaras as hc
D, OUT = pathlib.Path(sys.argv[1]), sys.argv[2]
MAT = {'blanco': ([.80, .80, .78, 1], 0, .42), 'grafito': ([.035, .038, .045, 1], 0, .5), 'opal': ([1, .86, .66, 1], 0, .5), 'negro': ([.012, .012, .014, 1], .4, .35),
       'acero': ([.45, .45, .47, 1], 1, .35), 'goma': ([.01, .01, .01, 1], 0, .9), 'bateria': ([.05, .05, .07, 1], 0, .6), 'placa': ([.02, .13, .07, 1], .1, .5), 'asiento': ([.012, .012, .014, 1], 0, .5),
       'helice': ([.02, .021, .024, 1], 0, .38), 'lente': ([.012, .018, .04, 1], .3, .04), 'cristal': ([.55, .65, .75, .16], 0, .03),
       'gris': ([.4, .42, .45, 1], 0, .5), 'rojo': ([.5, .01, .01, 1], 0, .3)}
C = np.array([-9., 0, 0])                                   # centro de la base
parts = []                                                  # nombre, material, V, F, desplazamiento del despiece
def repara(V, F, N):
    """Corrige las normales del CAD en caras astilla, que salen como rayas claras."""
    _, inv = np.unique(np.round(V, 3), axis=0, return_inverse=True); inv = inv.ravel(); T = V[F]
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); largo = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1); ar = np.linalg.norm(fn, axis=1)
    G, P = np.zeros((inv.max() + 1, 3)), np.zeros((len(V), 3))
    for i in range(3): np.add.at(G, inv[F[:, i]], fn); np.add.at(P, F[:, i], fn)
    G /= np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-12); P /= np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-12)
    astilla = np.ones(len(V), bool); astilla[F[ar > .02 * largo].ravel()] = False                      # vértices que solo tocan astillas
    return np.where((astilla | ((N * P).sum(1) < .5))[:, None], G[inv], N)
def palas(V, F, N, nr=46, m=22):
    """La malla del CAD da astillas a lo largo de la pala y se ve rayada: se corta por secciones y se rehace con una retícula limpia."""
    c = (V.min(0) + V.max(0)) / 2; t = trimesh.Trimesh(V, F); t.merge_vertices(merge_tex=True, merge_norm=True); q = V[:, :2] - c[:2]
    e = q[np.argmax(np.linalg.norm(q, axis=1))]; e = np.array([*e / np.linalg.norm(e), 0]); y = np.array([-e[1], e[0], 0]); R = np.abs(q @ e[:2]).max(); out = []
    h = t.slice_plane([c + e * 12.4, c - e * 12.4], [-e, e]); g = trimesh.graph.smooth_shade(h, angle=np.radians(35)); hub = (np.array(g.vertices), np.array(g.faces), np.array(g.vertex_normals))
    rs = np.r_[np.linspace(12, R * .9, nr - 12), R * (.9 + .0985 * np.sin(np.linspace(0, np.pi / 2, 13)[1:]))]; K = (1 - np.cos(np.linspace(0, np.pi, m))) / 2
    for s in (1, -1):
        A = []
        for r in rs:
            pol = max(t.section(plane_origin=c + s * e * r, plane_normal=e).discrete, key=len)[:-1]; h = (pol - c) @ y; i0, i1 = h.argmin(), h.argmax()
            ida, vta = (np.vstack([np.roll(pol, -a, 0)[:(b - a) % len(pol) + 1]]) for a, b in ((i0, i1), (i1, i0)))
            if ida[:, 2].mean() < vta[:, 2].mean(): ida, vta = vta[::-1], ida[::-1]                        # primero el extradós
            rem = lambda C: np.stack([np.interp(K, (d := np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]) / d[-1], C[:, j]) for j in range(3)], 1)
            A.append(np.vstack([rem(ida), rem(vta)[1:-1]]))
        A = np.array(A); n = A.shape[1]; W = np.vstack([A.reshape(-1, 3), A[-1].mean(0)]); i = np.arange(n); j = (i + 1) % n
        G = np.vstack([np.vstack([np.c_[k * n + i, k * n + j, (k + 1) * n + j], np.c_[k * n + i, (k + 1) * n + j, (k + 1) * n + i]]) for k in range(len(rs) - 1)] + [np.c_[(len(rs) - 1) * n + i, (len(rs) - 1) * n + j, np.full(n, len(W) - 1)]])
        G = hc.fuera(W - W.mean(0), G); w = trimesh.Trimesh(W, G, process=False); out.append((W, G, np.array(w.vertex_normals)))
    L = [hub] + out; d = np.cumsum([0] + [len(x[0]) for x in L]); return np.vstack([x[0] for x in L]), np.vstack([x[1] + k for x, k in zip(L, d)]), np.vstack([x[2] for x in L])
def add(n, m, V, F, off, keep=1., N=None):
    if N is not None and keep == 1: (V, F, N) = palas(V, F, N) if n == 'Helice' else (V, F, repara(V, F, N))
    if N is not None and keep == 1: parts.append((n, m, V, F, N, np.array(off, float))); return
    t = trimesh.Trimesh(V, F, process=False); t.merge_vertices(merge_tex=True, merge_norm=True); t.update_faces(t.nondegenerate_faces())
    if keep < 1: t = t.simplify_quadric_decimation(percent=1 - keep)
    s = trimesh.graph.smooth_shade(t, angle=np.radians(32))
    parts.append((n, m, np.asarray(s.vertices), np.asarray(s.faces), np.asarray(s.vertex_normals), np.array(off, float)))
CAB = {0: ('Carcasa_superior', 'blanco', 172), 1: ('Anillo_luz', 'opal', 66), 2: ('Carcasa_inferior', 'grafito', 48), 3: ('Canal_luz', 'gris', 48), 4: ('Canal_luz', 'gris', 48),
       5: ('Luz_trasera', 'rojo', 48), 6: ('Luz_trasera', 'negro', 48), 7: ('Orejas_bisagra', 'acero', 172), 8: ('Orejas_bisagra', 'acero', 172)}
ZE, ZB = 96, 134                                           # electrónica y batería
FUERA = ('inserto', 'arandela_M2', 'Junta_soporte', 'cinta_termica', 'lamina_silicona', 'espuma')      # interiores que no se ven
hechos, filas, iso = 0, [], {}
for r in pickle.load(open(D / 'v7.pkl', 'rb')):             # cada tornillo ISO 4762 trae cabeza y rosca en sólidos aparte
    if 'ISO_4762' not in r[0]: filas.append(r); continue
    iso.setdefault(r[0], []).append(r)
filas += [(p, r[0][1], np.vstack([x[2] for x in r]), None, None, 0) for p, r in iso.items()]
for path, col, V, F, N, k in filas:
    q = path.split('/'); hoja = q[-1]; g = q[2].split('|')[1] if len(q) > 3 else ''; sub = q[3].split('|')[1] if len(q) > 4 else ''
    if any(x in hoja for x in FUERA) or 'Ordenador_Pi' in sub: continue                                     # la Pi no viene en el STEP: sin sus tornillos sueltos
    c = (V.min(0) + V.max(0)) / 2 - C; rad = np.array([np.sign(c[0]) * .632, np.sign(c[1]) * .775, 0]); side = np.array([-rad[1], rad[0], 0]); o = rad * 62
    lado = side * np.sign(np.dot(c, side)); 
    if F is None:
        b0 = V.min(0), V.max(0); (V, F), N = hc.tornillo(V, 40), None; e = max(abs(V.min(0) - b0[0]).max(), abs(V.max(0) - b0[1]).max()); hechos += 1
        if e > .35: print('tornillo desviado', round(e, 2), hoja[:60])
    fino = 'acero' if any(x in hoja for x in ('ISO', 'DIN', 'pasador')) else None
    if 'cabezal_v12' in hoja: n, m, z = CAB[k]; add(n, m, V, F, [0, 0, z], N=N)
    elif g.startswith('E_Electronica_cabezal'):
        z = 172 if 'Bisagra' in sub and V[:, 2].min() > 25.5 else ZB if any(x in hoja for x in ('Bateria', 'goma_bateria', 'JST_XHP5')) else ZE
        m = fino or ('bateria' if 'Bateria_GNB' in hoja else 'acero' if 'biela' in hoja or 'casquillo' in hoja else col)
        add('Bateria' if z == ZB else 'Bisagra' if 'Bisagra' in sub else 'Interior', m, V, F, [0, 0, z], .35 if 'Regulador_Pololu' in hoja else .4 if 'Controladora' in hoja and k == 0 else 1., N=N)
    elif g.startswith('E_Electronica_base'):
        if 'Conector_brazo' in sub:
            brazo = any(x in hoja for x in ('conector_brazo', 'macho', 'junta', 'varilla'))
            add('Conector_brazo' if brazo else 'Conector_base', fino or col, V, F, o if brazo else [0, 0, 0], N=N)
        elif 'Camara_mapeo' in hoja and 'Cristal' not in hoja:
            if k in (0, 2, 10): continue                                                                   # pistas y pegatinas de la placa
            add('Camara_mapeo', 'lente' if k == 7 else col, V, F, [0, 0, 22], {5: .08, 7: .3, 9: .15, 3: .3, 12: .3, 13: .3, 8: .3, 6: .4}.get(k, 1.), N=N)
        elif 'Cristal' in hoja: add('Ventana_camara', 'cristal', V, F, [0, 0, -18], N=N)
        elif 'Camara_frontal' in sub: add('Camara_frontal', 'negro' if k != 1 or 'Caddx' not in hoja else 'lente', V, F, [-24, 0, 0], N=N)
        elif 'Puertos' in sub: add('Tapa_puertos' if 'Tapa' in hoja else 'Puertos', 'goma' if 'Tapa' in hoja else col, V, F, [34 if 'Tapa' in hoja else 0, 0, 0], N=N)
        else: add('Conector_central', fino or col, V, F, [0, 0, 28], N=N)
    elif g.startswith('E_Helice'): add('Helice' if 'helice' in hoja else 'Tornillos_helice', 'helice' if 'helice' in hoja else 'acero', V, F, o + [0, 0, 78], N=N)
    elif g.startswith('E_Tornilleria_brazo'):
        if 'Pletina' in hoja: add('Pletina', 'acero', V, F, o, N=N); continue
        z = V[:, 2].mean(); add('Tornillos_brazo', 'acero', V, F, o + ([0, 0, 38] if z > 15.5 and 'NUT' not in hoja else lado * 30), N=N)
    elif g.startswith('E_Tornilleria_base'):
        off = [0, 0, -34] if '7046' in hoja else [0, 0, 22] if V[:, 2].max() < -8 else [0, 0, 40] if V[:, 2].max() > 3 else [-24, 0, 8]
        add('Tornillos_base', 'acero', V, F, off, N=N)
    elif 'Brazo_mitad' in hoja: add('Brazo_mitad', 'blanco', V, F, o + lado * 14, N=N)
    elif 'Soporte_motor' in hoja: add('Soporte_motor', 'negro', V, F, o + [0, 0, 22], .5, N=N)
    elif 'motor_F2004' in hoja: add('Motor', 'negro', V, F, o + [0, 0, 54], N=N)
    elif 'Pasacables' in hoja: add('Pasacables', 'goma', V, F, o + [0, 0, 22], .4, N=N)
    elif 'Taco' in hoja: add('Taco', 'goma', V, F, o + [0, 0, -14], .5, N=N)
    elif 'P_Base' in hoja: add('Base', 'grafito', V, F, [0, 0, 0], N=N)
    elif 'Placa_asiento' in hoja: add('Placa_asiento', 'asiento', V, F, [0, 0, 34], N=N)
    elif 'Capsula' in hoja: add('Capsula_frontal', 'grafito', V, F, [-50, 0, -26], N=N)
    else: print('sin clasificar', path)
print(hechos, 'tornillos ISO 4762 regenerados')
for n, m, *_ in parts:                                      # la electrónica usa el color del CAD
    if not isinstance(m, str) and m not in MAT: MAT[m] = ([*(m or (.05, .05, .06)), 1], .6 if m and max(m) - min(m) > .3 and m[0] > .4 else 0, .5)
J = {}                                                      # una malla por grupo, material y desplazamiento
for n, m, V, F, N, o in parts: J.setdefault((n, m, tuple(np.round(o, 2))), []).append((V, F, N))
parts = [(n, m, np.vstack([v for v, _, _ in L]), np.vstack([f + d for (_, f, _), d in zip(L, np.cumsum([0] + [len(v) for v, _, _ in L]))]), np.vstack([w for _, _, w in L]), np.array(o)) for (n, m, o), L in J.items()]
conv = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)   # z arriba -> y arriba
buf = bytearray(); views, acc = [], []
def put(a, typ, ct, target=None, mm=False):
    b = a.tobytes(); buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}
    if target: v['target'] = target
    buf.extend(b); views.append(v); d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
    if mm: d['min'], d['max'] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
    acc.append(d); return len(acc) - 1
mats = list(MAT); G = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'meshes': [],
    'materials': [{'name': k if isinstance(k, str) else 'cad_%d_%d_%d' % tuple(int(x * 99) for x in k or (0, 0, 0)), 'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': me, 'roughnessFactor': r}, **({'emissiveFactor': [.9, .55, .22]} if k == 'opal' else {}), **({'alphaMode': 'BLEND'} if k == 'cristal' else {})} for k, (c, me, r) in MAT.items()]}
# despiece: montado 0-0,3 s, se abre hasta 2, se mantiene hasta 3,4 y se cierra en 5
K = np.array([0, .3, .8, 1.3, 2, 3.4, 3.9, 4.4, 5], '<f4'); E_ = [0, 0, .2, .75, 1, 1, .75, .2, 0]
tk = put(K, 'SCALAR', 5126, mm=True); sam, ch = [], []
for i, (n, m, V, F, N, o) in enumerate(parts):
    p = put(conv(V * .001).astype('<f4'), 'VEC3', 5126, 34962, True); q = put(conv(N).astype('<f4'), 'VEC3', 5126, 34962); f = put(F.astype('<u4').ravel(), 'SCALAR', 5125, 34963)
    G['meshes'].append({'name': n, 'primitives': [{'attributes': {'POSITION': p, 'NORMAL': q}, 'indices': f, 'material': mats.index(m)}]}); G['nodes'].append({'name': n, 'mesh': i})
    if np.any(o):
        t = conv(np.outer(E_, o) * .001).astype('<f4'); sam.append({'input': tk, 'output': put(t, 'VEC3', 5126), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sam) - 1, 'target': {'node': i, 'path': 'translation'}})
G['scenes'] = [{'nodes': list(range(len(parts)))}]; G['animations'] = [{'name': 'despiece', 'samplers': sam, 'channels': ch}]
G['accessors'], G['bufferViews'], G['buffers'] = acc, views, [{'byteLength': len(buf)}]
j = json.dumps(G).encode(); j += b' ' * (-len(j) % 4); buf += b'\0' * (-len(buf) % 4)
open(OUT, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
print(len(parts), 'piezas', sum(len(p[3]) for p in parts), 'triángulos')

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
# Vista «electrónica»: desplazamiento de cada componente; lo que no está aquí se oculta. Primera coincidencia de la ruta.
ELEC = [('goma_antivibracion', (0, 48, 0)), ('separador_apilado', (0, 48, 0)), ('arandela_nylon', (0, 74, 0)), ('Pila_de_vuelo/ISO', (0, 84, 0)), ('Ordenador_Pi/ISO', (0, -64, 0)), ('Regulador_5V/ISO', (30, 62, 0)), ('Interruptor/ISO', (-40, 26, 26)),
        ('Bateria_GNB', (0, 0, 56)), ('goma_bateria', (0, 0, 72)), ('JST_XHP5', (0, 0, 56)), ('Interruptor_placa', (-40, 26, 10)), ('Condensador', (-34, 34, 40)), ('XT30_bateria', (0, 0, 56)), ('XT30_dron', (-6, 0, 24)), ('JST_dron', (-24, 0, 0)), ('Samtec_cabezal', (0, 0, -24)), ('Samtec_base', (0, 0, -34)), ('Boton', (56, 0, -44)), ('Tira_luz', (0, 0, -8)), ('ESC_', (0, 34, 0)), ('Controladora', (0, 62, 0)), ('Regulador_Pololu', (30, 46, 0)), ('Raspberry_Pi_Zero', (0, -44, 0)),
        ('GNSS', (36, 0, 28)), ('brida_gnss', (36, 0, 42)), ('Receptor', (52, 0, 0)), ('brida_receptor', (52, 0, 12)), ('Antena_receptor', (0, -66, 34)), ('Emisor_video', (-50, -32, 8)), ('Antena_video', (-46, -34, 30)), ('bastidor', (0, 0, 0)), ('tapeta_conectores', (-18, 0, 0)),
        ('marco_conector', (0, 0, -24)), ('Cristal', (0, 0, -66)), ('Camara_mapeo', (0, 0, -50)), ('Camara_frontal', (-44, 0, -24)), ('Tapa_goma', (76, 0, -44)), ('Puertos_y_boton', (56, 0, -44)), ('Conector_brazo', None)]
NOMBRE = {'Bateria_GNB': 'bateria', 'Interruptor_placa': 'interruptor', 'Condensador': 'condensador', 'XT30_dron': 'xt30', 'Tira_luz': 'led', 'ESC_': 'esc', 'Controladora': 'controladora', 'Regulador_Pololu': 'regulador', 'Raspberry_Pi_Zero': 'pi', 'GNSS': 'gnss', 'Receptor': 'receptor', 'Antena_receptor': 'antena_rx',
          'Emisor_video': 'emisor', 'Antena_video': 'antena_vtx', 'Samtec_base': 'central', 'Camara_mapeo': 'mapeo', 'Camara_frontal': 'frontal', 'Puertos_y_boton': 'puertos', 'Conector_brazo': 'motor'}
FIJO = ('ISO 1207', 'conector_base_v2/ISO')
MODO, caja = [None, ''], {}                                 # vista electrónica y giro de apertura de la pieza en curso
def modo(path, V, rad):
    """Fija la vista «electrónica» y la bisagra para la pieza en curso, y guarda la caja de cada componente con nombre."""
    mov = 'tapa' if 'cabezal_v12' in path and k in (0, 7, 8) else 'biela' if 'Bisagra_tapa' in path else ''
    hit = next(((q, e) for q, e in ELEC if q in path), None) if 'E_Electronica' in path and not any(x in path for x in ('inserto', 'Bisagra', 'Pestillos', 'ISO_7046', 'ISO_1207', 'Conector_central_base', 'Conector_central_cabezal/ISO')) else None
    e = None
    if hit:
        e = hit[1] if hit[1] is not None else tuple(rad * 36 + [0, 0, -42])
        if hit[0] in NOMBRE and (hit[0] != 'Conector_brazo' or 'del_izq' in path) and 'Tira_luz_izq' not in path: caja.setdefault(NOMBRE[hit[0]], []).append((V.min(0) + e, V.max(0) + e))
    MODO[:] = [None if e is None else tuple(np.round(e, 2)), mov]
def add(n, m, V, F, off, keep=1., N=None):
    if N is not None and keep == 1: (V, F, N) = palas(V, F, N) if n == 'Helice' else (V, F, repara(V, F, N))
    if N is not None and keep == 1: parts.append((n, m, V, F, N, np.array(off, float), *MODO)); return
    t = trimesh.Trimesh(V, F, process=False); t.merge_vertices(merge_tex=True, merge_norm=True); t.update_faces(t.nondegenerate_faces())
    if keep < 1: t = t.simplify_quadric_decimation(percent=1 - keep)
    s = trimesh.graph.smooth_shade(t, angle=np.radians(32))
    parts.append((n, m, np.asarray(s.vertices), np.asarray(s.faces), np.asarray(s.vertex_normals), np.array(off, float), *MODO))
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
    if any(x in hoja for x in FUERA): continue
    c = (V.min(0) + V.max(0)) / 2 - C; rad = np.array([np.sign(c[0]) * .632, np.sign(c[1]) * .775, 0]); side = np.array([-rad[1], rad[0], 0]); o = rad * 62
    lado = side * np.sign(np.dot(c, side)); modo(path, V, rad)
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
# Raspberry Pi Zero 2 W: no viene en el STEP. Volumen simple con las medidas públicas (65 x 30 mm, taladros a 58 x 23) centrado en sus cuatro tornillos
pi = [('placa', (65, 1.4, 30), (0, 0, 0)), ('negro', (15, 1.2, 15), (4, -1.3, 0)), ('acero', (12, 1.4, 9), (-14, -1.4, 3)), ('acero', (11, 3.2, 7.5), (20, -2.3, 11.5)), ('acero', (7.5, 2.6, 5.5), (-9, -2, -12.5)), ('acero', (7.5, 2.6, 5.5), (-21.5, -2, -12.5))]
for m, t_, p in pi:
    b = trimesh.creation.box(t_); V = np.array(b.vertices) + [-6.5, -17.3, 25] + p; k = 0; modo('E_Electronica_cabezal/Raspberry_Pi_Zero', V, np.zeros(3)); add('Interior', m, V, np.array(b.faces), [0, 0, ZE])
def caja_simple(ruta, m, a, b, n='Interior', off=(0, 0, ZE)):
    c = trimesh.creation.box(np.subtract(b, a)); V = np.array(c.vertices) + np.add(a, b) / 2; modo(ruta, V, np.zeros(3)); add(n, m, V, np.array(c.faces), off)
# Las otras piezas que faltan en el STEP: cajas con las medidas que da el proyecto BeluG; el XT30 y los conectores, en dos cuerpos
MAT['ambar'] = ([.75, .38, .03, 1], 0, .5); MAT['hueso'] = ([.72, .69, .6, 1], 0, .6); MAT['luz'] = ([1, .8, .5, 1], 0, .5)
caja_simple('E_Electronica_cabezal/XT30_dron', 'ambar', (-54.9, -1.38, 13.6), (-49.3, 8.78, 22.5))
caja_simple('E_Electronica_cabezal/XT30_bateria', 'ambar', (-54.73, -1.48, 22.7), (-49.48, 8.88, 33.7), 'Bateria', (0, 0, ZB))
caja_simple('E_Electronica_cabezal/JST_dron', 'hueso', (-63.27, -7.55, 17), (-57.52, 7.35, 27))
caja_simple('E_Electronica_cabezal/Samtec_cabezal', 'negro', (-24.1, -10.7, 1), (-1.5, 10.7, 5.1), 'Conector_central', (0, 0, 40))
caja_simple('E_Electronica_base/Samtec_base', 'placa', (-27.7, -14.7, -1.9), (-1.5, 14.7, -.7), 'Conector_central', (0, 0, 28))
caja_simple('E_Electronica_base/Samtec_base', 'negro', (-24.1, -10.7, -.7), (-1.5, 10.7, 1), 'Conector_central', (0, 0, 28))
caja_simple('E_Electronica_base/Boton', 'negro', (7.5, -3.9, -10.6), (10.3, 3.3, -3.4), 'Puertos', (0, 0, 0))
cn = np.vstack([r[2] for r in filas if 'cabezal_v12' in r[0] and r[5] == 3])    # tira de luz: banda de 2 mm que sigue el canal, llevada a su caja
ang = np.arctan2(cn[:, 1], cn[:, 0]); bs = np.linspace(.02, np.pi - .02, 60); L_ = np.array([cn[(d := np.abs(ang - a)) < .06][np.linalg.norm(cn[d < .06][:, :2], axis=1).argmax()] for a in bs])
a, b = np.array([-55.5, 2.9, 12.9]), np.array([56.2, 31.3, 24]); L_ = a + (L_ - L_.min(0)) / np.ptp(L_, 0) * (b - a)
L_ = np.stack([np.convolve(np.pad(L_[:, j], 3, 'edge'), np.ones(7) / 7, 'valid') for j in range(3)], 1)
for s_, q in ((1, 'der'), (-1, 'izq')):
    P_ = L_ * [1, s_, 1]; W = np.vstack([P_ + [0, 0, 1], P_ - [0, 0, 1], (P_ - [0, 0, 1]) * [.99, .97, 1], (P_ + [0, 0, 1]) * [.99, .97, 1]]); n_ = len(P_); i = np.arange(n_ - 1)
    T_ = np.vstack([np.vstack([np.c_[u * n_ + i, u * n_ + i + 1, v_ * n_ + i + 1], np.c_[u * n_ + i, v_ * n_ + i + 1, v_ * n_ + i]]) for u, v_ in ((0, 1), (1, 2), (2, 3), (3, 0))]); T_ = T_ if s_ > 0 else T_[:, ::-1]
    modo('E_Electronica_cabezal/Tira_luz_' + q, W, np.zeros(3)); add('Tira_luz', 'luz', W, T_, [0, 0, 57])
print(hechos, 'tornillos ISO 4762 regenerados')
for n, m, *_ in parts:                                      # la electrónica usa el color del CAD
    if not isinstance(m, str) and m not in MAT: MAT[m] = ([*(m or (.05, .05, .06)), 1], .6 if m and max(m) - min(m) > .3 and m[0] > .4 else 0, .5)
J = {}                                                      # una malla por grupo, material y desplazamiento
for n, m, V, F, N, o, e, mv in parts: J.setdefault((n, m, tuple(np.round(o, 2)), e, mv), []).append((V, F, N))
parts = [(n, m, np.vstack([v for v, _, _ in L]), np.vstack([f + d for (_, f, _), d in zip(L, np.cumsum([0] + [len(v) for v, _, _ in L]))]), np.vstack([w for _, _, w in L]), np.array(o), e, mv) for (n, m, o, e, mv), L in J.items()]
conv = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)   # z arriba -> y arriba
buf = bytearray(); views, acc = [], []
def put(a, typ, ct, target=None, mm=False):
    b = a.tobytes(); buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}
    if target: v['target'] = target
    buf.extend(b); views.append(v); d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
    if mm: d['min'], d['max'] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
    acc.append(d); return len(acc) - 1
mats = list(MAT); G = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'meshes': [],
    'materials': [{'name': k if isinstance(k, str) else 'cad_%d_%d_%d' % tuple(int(x * 99) for x in k or (0, 0, 0)), 'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': me, 'roughnessFactor': r}, **({'emissiveFactor': [.9, .55, .22]} if k in ('opal', 'luz') else {}), **({'alphaMode': 'BLEND'} if k == 'cristal' else {})} for k, (c, me, r) in MAT.items()]}
# Una sola animación con tres tramos que empiezan montados: despiece 0,3-2 (y cierre 3,4-5), carcasa 6-7,4 y electrónica 8-10
K = np.array([0, .3, .8, 1.3, 2, 3.4, 3.9, 4.4, 5, *np.linspace(6, 7.4, 15), 8, 8.3, 8.6, 9.1, 9.6, 10, 10.2], '<f4'); suave = lambda u: u * u * (3 - 2 * u)
E_ = np.r_[[0, 0, .2, .75, 1, 1, .75, .2, 0], np.zeros(22)]; EL = np.r_[np.zeros(24), [0, 0, 0, .35, .85, 1, 1]]; AB = np.r_[np.zeros(9), suave(np.linspace(0, 1, 15)), np.zeros(7)]; VE = np.r_[np.ones(24), [1, .5, .001, .001, .001, .001, .001]]
EJE, OREJA = np.array([-62.4, 0, 28.]), np.array([-60.6, 0, 20.])        # ejes de la biela: en el bastidor y en la carcasa
def giro(V, c, a): co, se = np.cos(a), np.sin(a); d = V - c; return c + np.stack([d[..., 0] * co - d[..., 2] * se, d[..., 1], d[..., 0] * se + d[..., 2] * co], -1)
tk = put(K, 'SCALAR', 5126, mm=True); sam, ch = [], []
def canal(i, path, a): sam.append({'input': tk, 'output': put(a.astype('<f4'), 'VEC4' if path == 'rotation' else 'VEC3', 5126), 'interpolation': 'LINEAR'}); ch.append({'sampler': len(sam) - 1, 'target': {'node': i, 'path': path}})
for i, (n, m, V, F, N, o, e, mv) in enumerate(parts):
    p = put(conv(V * .001).astype('<f4'), 'VEC3', 5126, 34962, True); q = put(conv(N).astype('<f4'), 'VEC3', 5126, 34962); f = put(F.astype('<u4').ravel(), 'SCALAR', 5125, 34963)
    G['meshes'].append({'name': n, 'primitives': [{'attributes': {'POSITION': p, 'NORMAL': q}, 'indices': f, 'material': mats.index(m)}]}); G['nodes'].append({'name': n, 'mesh': i})
    T = np.outer(E_, o) + (np.outer(EL, e) if e is not None else 0)
    if mv:                                                  # la biela gira 85° sobre el bastidor y la carcasa 68° sobre la biela
        ang, bi = (np.radians(68) * AB if mv == 'tapa' else np.radians(-85) * AB), np.radians(-85) * AB
        T = T + np.array([giro(OREJA, EJE, w) - giro(np.zeros(3), np.zeros(3), 0) - giro(OREJA, np.zeros(3), a) if mv == 'tapa' else EJE - giro(EJE, np.zeros(3), a) for w, a in zip(bi, ang)])
        canal(i, 'rotation', np.stack([0 * ang, 0 * ang, np.sin(ang / 2), np.cos(ang / 2)], 1))
    if np.any(T): canal(i, 'translation', conv(T * .001))
    if e is None: canal(i, 'scale', np.repeat(VE[:, None], 3, 1))
et = {n: conv(np.array([(np.min([x[0] for x in L], 0) + np.max([x[1] for x in L], 0)) / 2000]))[0].round(4).tolist() for n, L in caja.items()}
print(json.dumps(et))                                       # centro de cada componente con la electrónica abierta, para las etiquetas de data.json
G['scenes'] = [{'nodes': list(range(len(parts)))}]; G['animations'] = [{'name': 'despiece', 'samplers': sam, 'channels': ch}]
G['accessors'], G['bufferViews'], G['buffers'] = acc, views, [{'byteLength': len(buf)}]
j = json.dumps(G).encode(); j += b' ' * (-len(j) % 4); buf += b'\0' * (-len(buf) % 4)
open(OUT, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
print(len(parts), 'piezas', sum(len(p[3]) for p in parts), 'triángulos')

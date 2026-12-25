"""Monta models/belug.glb a partir de las mallas del STEP (listas [nombre, color, V, F, N] en mm, eje z hacia arriba).
Uso: python3 modelo.py <carpeta con conj.pkl, superior.pkl, inferior.pkl, anillo.pkl, lente.pkl> <salida.glb>
Fuera del modelo a propósito: controladora, regulador y emisor (sin decidir), insertos y tuercas.
Las hélices y las cámaras no vienen en el STEP: salen de helice_y_camaras.py."""
import sys, pickle, json, struct, pathlib, numpy as np, trimesh
import helice_y_camaras as hc
D, OUT = pathlib.Path(sys.argv[1]), sys.argv[2]
MAT = {'blanco': ([.80, .80, .78, 1], 0, .42), 'grafito': ([.035, .038, .045, 1], 0, .5), 'opal': ([1, .86, .66, 1], 0, .5), 'negro': ([.012, .012, .014, 1], .4, .35),
       'acero': ([.45, .45, .47, 1], 1, .35), 'goma': ([.01, .01, .01, 1], 0, .9), 'bateria': ([.05, .05, .07, 1], 0, .6), 'placa': ([.02, .13, .07, 1], .1, .5), 'asiento': ([.012, .012, .014, 1], 0, .5),
       'helice': ([.02, .021, .024, 1], 0, .38), 'lente': ([.012, .018, .04, 1], .3, .04), 'cristal': ([.55, .65, .75, .16], 0, .03)}
C = np.array([-9., 0, 0])                                   # centro de la base
parts = []                                                  # nombre, material, V, F, desplazamiento del despiece
def add(n, m, V, F, off, keep=1., N=None):
    if N is not None and keep == 1: parts.append((n, m, V, F, N, np.array(off, float))); return
    t = trimesh.Trimesh(V, F, process=False); t.merge_vertices(merge_tex=True, merge_norm=True); t.update_faces(t.nondegenerate_faces())
    if keep < 1: t = t.simplify_quadric_decimation(percent=1 - keep)
    s = trimesh.graph.smooth_shade(t, angle=np.radians(32))
    parts.append((n, m, np.asarray(s.vertices), np.asarray(s.faces), np.asarray(s.vertex_normals), np.array(off, float)))
for f, m, z in (('superior', 'blanco', 157), ('anillo', 'opal', 122), ('lente', 'opal', 122), ('inferior', 'grafito', 60)):
    for _, _, V, F, N in pickle.load(open(D / f'{f}.pkl', 'rb')): add(f, m, V, F, (0, 0, z), N=N)
SKIP = ('Cabezal', 'Controladora', 'Regulador', 'Emisor', 'Inserto', 'Tuerca', 'Tornillo_frontal')
for path, _, V, F, N in pickle.load(open(D / 'conj.pkl', 'rb')):
    n = path.split('/')[-1].split('|')[0]
    if n.startswith(SKIP): continue
    if n.startswith('Tornillo'): (V, F), N = hc.tornillo(V), None
    c = (V.min(0) + V.max(0)) / 2 - C; rad = np.array([np.sign(c[0]) * .632, np.sign(c[1]) * .775, 0])
    side = np.array([-rad[1], rad[0], 0]); o = rad * 45
    if n.startswith('Tornillo_camara'): add(n, 'acero', V, F, [0, 0, 28])
    elif n.startswith('Brazo_mitad'): add(n, 'blanco', V, F, o + side * 13 * np.sign(np.dot(c, side)), N=N)
    elif n.startswith('Soporte_motor'): add(n, 'negro', V, F, o + [0, 0, 22], N=N)
    elif n.startswith('Motor'):
        add(n, 'negro', V, F, o + [0, 0, 48], N=N)
        eje = np.array([*(V.min(0) + V.max(0))[:2] / 2, V[:, 2].min() + 13.8]); (hv, hf), (tv, tf) = hc.helice(np.sign(eje[0] * eje[1]))
        add('Helice' + n[5:], 'helice', hv + eje, hf, o + [0, 0, 70]); add('Tornillos_helice' + n[5:], 'acero', tv + eje, tf, o + [0, 0, 70])
    elif n.startswith('Tornillo_motor'): add(n, 'acero', V, F, o + [0, 0, 35])
    elif n.startswith('Taco'): add(n, 'goma', V, F, o + [0, 0, -14], N=N)
    elif n.startswith(('Tornillo_pata', 'Tornillo_soporte')): add(n, 'acero', V, F, o + side * 30 * np.sign(np.dot(c, side)))
    elif n.startswith('Tornillo_raiz'): add(n, 'acero', V, F, [0, 0, -28])
    elif n.startswith(('Tornillo_base', 'Pasador')): add(n, 'acero', V, F, [0, 0, 46], N=N)
    elif n.startswith('Magnet'): add(n, 'placa', V, F, o, .4, N=N)
    elif n == 'Base': add(n, 'grafito', V, F, [0, 0, 0], N=N)
    elif n.startswith('Placa_asiento'): add(n, 'asiento', V, F, [0, 0, 36], N=N)
    elif n.startswith('Capsula'): add(n, 'grafito', V, F, [-46, 0, -24], N=N)
    elif n == 'Bateria': add(n, 'bateria', V, F, [0, 0, 88], N=N)
    elif n == 'ESC' or n.startswith('=>'): add(n if n == 'ESC' else 'GNSS', 'placa', V, F, [0, 0, 88], .5 if n != 'ESC' else 1., N=N)
    else: print('sin clasificar', n)
for m, (V, F) in hc.camara_mapeo().items(): add('Camara_mapeo_' + m, 'negro' if m == 'asiento' else m, V, F, [0, 0, 20])
add('Ventana_camara', 'cristal', *hc.cristal(), [0, 0, -16])
for m, (V, F) in hc.camara_frontal().items(): add('Camara_frontal_' + m, m, V, F, [-20, 0, 0])
conv = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)   # z arriba -> y arriba
buf = bytearray(); views, acc = [], []
def put(a, typ, ct, target=None, mm=False):
    b = a.tobytes(); buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}
    if target: v['target'] = target
    buf.extend(b); views.append(v); d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
    if mm: d['min'], d['max'] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
    acc.append(d); return len(acc) - 1
mats = list(MAT); G = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'meshes': [],
    'materials': [{'name': k, 'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': me, 'roughnessFactor': r}, **({'emissiveFactor': [.9, .55, .22]} if k == 'opal' else {}), **({'alphaMode': 'BLEND'} if k == 'cristal' else {})} for k, (c, me, r) in MAT.items()]}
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

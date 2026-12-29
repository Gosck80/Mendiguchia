"""Genera models/origon.glb: base robótica, anclaje, tracción y columna de ORIGON, con la silla traslúcida.

Uso: python3 modelo.py <carpeta con ensamblaje.json> <carpeta con los .glb de cada STEP> <salida.glb>
Los .glb salen de los STEP de Fusion con cascadio (0,15 mm de flecha y 0,35 rad; la silla, 0,6 mm y 0,5 rad).
La animación «vistas» lleva un tramo por botón del visor (TRAMOS); cada tramo empieza con la base sola montada.
Después: npx gltf-transform meshopt salida.glb models/origon.glb
Las cabezas del anclaje están modeladas en posición anclada; la libre se deduce de la
leva: carro 17 mm arriba, cabezas a -90° y cremallera 6,3 mm atrás.
"""
import json, os, sys
import numpy as np, trimesh

src, partes, salida = sys.argv[1:4]
MM = .001
MAT = {
    'negro':    ((.028, .03, .034), .5, 0),
    'azul':     ((.018, .045, .16), .45, 0),
    'aluminio': ((.62, .64, .67), .38, .75),
    'acero':    ((.42, .43, .45), .36, .8),
    'anclaje':  ((.13, .14, .16), .42, .7),
    'cabezas':  ((.95, .33, .04), .4, .1),
    'goma':     ((.05, .05, .055), .85, 0),
    'poliuretano': ((.20, .21, .23), .7, 0),
    'difusor':  ((.9, .92, .95), .3, 0),
    'motor':    ((.30, .31, .33), .35, .8),
    'pcb':      ((.03, .16, .12), .5, 0),
    'condensador': ((.07, .14, .26), .45, .1),
    'silla':    ((.10, .27, .62), .55, 0, .30),
    'carril':   ((.55, .58, .62), .35, .3, .42),
}
# prefijo -> (nodo, material)
GRUPO = {
    'P01': ('chasis', 'aluminio'), 'P02': ('traccion', 'aluminio'), 'P03': ('traccion', 'aluminio'),
    'P04': ('traccion', 'acero'), 'P07': ('traccion', 'aluminio'), 'C01': ('traccion', 'poliuretano'),
    'C02': ('traccion', 'acero'), 'C04': ('traccion', 'aluminio'), 'C05': ('traccion', 'goma'),
    'C06': ('traccion', 'motor'), 'C07_2': ('traccion', 'poliuretano'), 'C07': ('traccion', 'acero'),
    'T01': ('chasis', 'acero'), 'T04': ('chasis', 'acero'), 'E01': ('chasis', 'pcb'),
    'E02': ('chasis', 'pcb'), 'E03': ('chasis', 'pcb'), 'E04': ('chasis', 'condensador'),
    'E06': ('chasis', 'negro'), 'P12': ('chasis', 'aluminio'),
    'P11': ('aro', 'azul'), 'C10': ('aro', 'aluminio'), 'C11': ('aro', 'goma'),
    'P09': ('tapa', 'azul'), 'P10': ('tapa', 'difusor'),
    'P13': ('columna', 'acero'), 'P15': ('columna', 'acero'), 'C13': ('columna', 'negro'),
    'C15': ('columna', 'negro'), 'P16': ('columna', 'azul'), 'P19': ('columna', 'anclaje'),
    'P18': ('columna', 'acero'), 'C16': ('columna', 'acero'),
    'P20': ('columna', 'anclaje'), 'T17': ('columna', 'acero'),
    'A01': ('ancla', 'anclaje'), 'A02': ('ancla', 'anclaje'), 'A11': ('ancla', 'acero'),
    'A09': ('ancla', 'negro'), 'A15': ('ancla', 'acero'), 'A13': ('ancla', 'acero'),
    'A05': ('carro', 'aluminio'), 'A12': ('carro', 'poliuretano'),
    'A04': ('cremallera', 'acero'), 'A08': ('leva', 'aluminio'),
    'P05': ('traccion', 'aluminio'), 'P06': ('traccion', 'acero'),
    'Bas': ('silla', 'silla'), 'Her': ('silla', 'silla'), 'Cub': ('silla', 'silla'), 'Res': ('silla', 'silla'), 'emb': ('silla', 'silla'),
    'Bis': ('silla', 'silla'), 'Asi': ('asiento', 'silla'), 'FOA': ('silla', 'silla'), 'Cab': ('cabecero', 'silla'),
    'A03': ('cabeza', 'cabezas'), 'A17': ('cabeza', 'acero'),
}
YUP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
geo, pivote = {}, {}


def mete(nodo, mat, v, n, f):
    geo.setdefault(nodo, {}).setdefault(mat, []).append((v, n, f))


def aristas_vivas(m, grados=32):
    """Triángulos sueltos con normales suavizadas solo entre caras a menos de `grados`."""
    v, f = m.vertices, np.asarray(m.faces)
    cr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    lar = np.linalg.norm(cr, axis=1)
    f, cr, lar = f[lar > 0], cr[lar > 0], lar[lar > 0]
    u = cr / lar[:, None]
    _, inv = np.unique(np.round(v[f.ravel()] * 1e6).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    orden = np.argsort(inv, kind='stable')
    N = np.empty((len(inv), 3))
    for ig in np.split(orden, np.flatnonzero(np.diff(inv[orden])) + 1):
        c = ig // 3
        N[ig] = ((u[c] @ u[c].T) > np.cos(np.radians(grados))) @ cr[c]
    return v[f.ravel()], N / np.linalg.norm(N, axis=1, keepdims=True), np.arange(len(inv)).reshape(-1, 3)


cache = {}
for o in json.load(open(os.path.join(src, 'ensamblaje.json')))['occs']:
    b = o['file'][:-5]
    ruta = os.path.join(partes, b + '.glb')
    clave = next((k for k in (b[:5], b[:3]) if k in GRUPO), None)
    if clave is None or not os.path.exists(ruta):
        continue
    if b not in cache:
        cache[b] = aristas_vivas(trimesh.load(ruta, force='mesh', process=False))
    v0, n0, caras = cache[b]
    T = np.array(o['T'], float).reshape(4, 4)
    v = (v0 @ T[:3, :3].T + T[:3, 3] * .01)
    n = n0 @ T[:3, :3].T
    nodo, mat = GRUPO[clave]
    if nodo == 'cabeza':
        c = (v.min(0) + v.max(0)) / 2
        i = int(np.argmin([abs(c[1] - y * MM) for y in (-51, -24, 24, 51)]))
        nodo = f'cabeza{i + 1}'
        pivote[nodo] = np.array([0, (-51, -24, 24, 51)[i] * MM, 0])
    if clave == 'FOA':                                   # espuma del asiento (gira) y del respaldo (fija)
        z = v[caras.ravel(), 2].reshape(-1, 3).mean(1)
        for q, dest in ((z < .5, 'asiento'), (z >= .5, 'silla')):
            i = caras[q].ravel()
            mete(dest, mat, v[i], n[i], np.arange(len(i)).reshape(-1, 3))
        continue
    if clave == 'Her':                                   # eje de giro del asiento
        pivote['asiento'] = np.array([0, *((v.min(0) + v.max(0)) / 2)[1:]])
    mete(nodo, mat, v, n, caras)
pivote['cabecero'] = np.array([0, .2235, 1.036])         # eje de la bisagra oculta
print('eje del asiento', pivote['asiento'])

# Carril de 40 x 22 (plano ORG-MON-104): boca de 8, alojamiento de 28 x 8 bajo labios de 8 mm
def caja(x0, x1, z0, z1, L=.3):
    m = trimesh.creation.box((x1 - x0, L, z1 - z0))
    m.apply_translation(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    mete('carril', 'carril', *aristas_vivas(m))


for x0, x1, z0, z1 in ((-20, 20, -22, -16), (-20, -14, -16, -8), (14, 20, -16, -8), (-20, -4, -8, 0), (4, 20, -8, 0)):
    caja(x0 * MM, x1 * MM, z0 * MM, z1 * MM)

# ---------- animación (segundos; alturas de despiece en m)
S = lambda k: k * k * (3 - 2 * k)
HZ = 20
TRAMOS = {'despiece': (0, 2), 'carcasa': (3, 3.1), 'anclaje': (4, 8), 'traccion': (10, 10.1), 'silla': (11, 19)}
t = np.arange(0, 19.5 + 1e-6, 1 / HZ)      # medio segundo de margen: en el final exacto, el visor vuelve a cero


def tramo(pts):
    """Interpolación suave entre (tiempo, valor)."""
    out = np.zeros_like(t)
    for i, x in enumerate(t):
        if x <= pts[0][0]: out[i] = pts[0][1]; continue
        out[i] = pts[-1][1]
        for (a, va), (b, vb) in zip(pts, pts[1:]):
            if x <= b: out[i] = va + (vb - va) * S((x - a) / (b - a)); break
    return out


def oculta(*nombres):
    """1 visible, casi 0 oculto durante los tramos dados (tras su primer instante)."""
    out = np.ones_like(t)
    for q in nombres:
        a, b = TRAMOS[q]
        out[(t > a + 1e-6) & (t < b + .5)] = 1e-4
    return out


sube = lambda h: np.where(t < 2.5, tramo([(0, 0), (2, h)]), 0)
# anclaje: gira las cabezas a libre, sube el carro, lo baja y vuelve a trabar bajo los labios
libre_g = tramo([(4.05, 0), (4.75, 1), (7.15, 1), (7.95, 0)])        # 1 = cabezas alineadas
libre_z = tramo([(4.75, 0), (5.55, 1), (6.35, 1), (7.15, 0)])        # 1 = carro arriba
# silla: cinco segundos en uso, después cabecero y asiento
giro = {'cabecero': tramo([(16, 0), (17.4, np.radians(167))]), 'asiento': tramo([(17.4, 0), (18.8, -np.pi / 2)])}
MOV = {'ancla': sube(.10), 'traccion': sube(.21), 'chasis': sube(.29), 'aro': sube(.43), 'tapa': sube(.49), 'columna': sube(.53)}
VIS = {
    'ancla': oculta('traccion'), 'carril': oculta('traccion'), 'traccion': oculta('anclaje'),
    'chasis': oculta('anclaje', 'traccion'), 'columna': oculta('anclaje', 'traccion'),
    'aro': oculta('carcasa', 'anclaje', 'traccion'), 'tapa': oculta('carcasa', 'anclaje', 'traccion'),
    'silla': 1.0001 - oculta('silla'),                      # solo sale en su tramo
}
nodos = ['carril', 'ancla', 'traccion', 'chasis', 'aro', 'tapa', 'columna', 'silla', 'asiento', 'cabecero', 'carro', 'cremallera', 'leva'] + [f'cabeza{i}' for i in range(1, 5)]
PADRE = {'carro': 'ancla', 'leva': 'ancla', 'cremallera': 'carro', 'asiento': 'silla', 'cabecero': 'silla', **{f'cabeza{i}': 'carro' for i in range(1, 5)}}

# ---------- escritura del GLB
buf, vistas, acc = bytearray(), [], []


def dato(a, tipo, comp, minmax=False, target=None):
    while len(buf) % 4: buf.append(0)
    vistas.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, **({'target': target} if target else {})})
    buf.extend(a.tobytes())
    r = {'bufferView': len(vistas) - 1, 'componentType': comp, 'count': len(a), 'type': tipo}
    if minmax: r['min'] = np.atleast_1d(a.min(0)).tolist(); r['max'] = np.atleast_1d(a.max(0)).tolist()
    acc.append(r)
    return len(acc) - 1


mats = list(MAT)
g = {'asset': {'version': '2.0', 'generator': 'origon/modelo.py'}, 'scene': 0, 'meshes': [], 'nodes': [], 'materials': []}
for k in mats:
    c, r, me, *al = MAT[k]
    g['materials'].append({'name': k, 'pbrMetallicRoughness': {'baseColorFactor': [*c, al[0] if al else 1], 'roughnessFactor': r, 'metallicFactor': me},
                           **({'alphaMode': 'BLEND'} if al else {})})
for nodo in nodos:
    p0 = pivote.get(nodo, np.zeros(3))
    prims = []
    for mat, trozos in geo[nodo].items():
        V, N, F, k = [], [], [], 0
        for v, n, f in trozos:
            V.append((v - p0) @ YUP.T); N.append(n @ YUP.T); F.append(f + k); k += len(v)
        V, N = np.vstack(V).astype('<f4'), np.vstack(N).astype('<f4')
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        prims.append({'attributes': {'POSITION': dato(V, 'VEC3', 5126, True, 34962), 'NORMAL': dato(N, 'VEC3', 5126, target=34962)},
                      'indices': dato(np.vstack(F).astype('<u4').ravel(), 'SCALAR', 5125, target=34963), 'material': mats.index(mat)})
    g['meshes'].append({'name': nodo, 'primitives': prims})
    g['nodes'].append({'name': nodo, 'mesh': len(g['meshes']) - 1, 'translation': (YUP @ p0).tolist(), **({'scale': [1e-4] * 3} if nodo == 'silla' else {})})
for h, p in PADRE.items():
    g['nodes'][nodos.index(p)].setdefault('children', []).append(nodos.index(h))
g['scenes'] = [{'nodes': [i for i, n in enumerate(nodos) if n not in PADRE]}]

ti = dato(t.astype('<f4'), 'SCALAR', 5126, True)
an = {'name': 'vistas', 'samplers': [], 'channels': []}


def canal(nodo, ruta, a, tipo):
    an['samplers'].append({'input': ti, 'output': dato(a.astype('<f4'), tipo, 5126), 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': nodos.index(nodo), 'path': ruta}})


O = np.zeros_like(t)
for n, y in MOV.items(): canal(n, 'translation', np.c_[O, y, O], 'VEC3')
for n, y in VIS.items(): canal(n, 'scale', np.c_[y, y, y], 'VEC3')
for n, a in giro.items(): canal(n, 'rotation', np.c_[np.sin(a / 2), O, O, np.cos(a / 2)], 'VEC4')
canal('carro', 'translation', np.c_[O, .017 * libre_z, O], 'VEC3')
canal('cremallera', 'translation', np.c_[O, O, -.0063 * libre_g], 'VEC3')
canal('leva', 'translation', np.c_[O, O, -.017 * libre_z - .0063 * libre_g], 'VEC3')
for i in range(1, 5):
    a = -np.pi / 2 * libre_g
    canal(f'cabeza{i}', 'rotation', np.c_[O, np.sin(a / 2), O, np.cos(a / 2)], 'VEC4')
g['animations'] = [an]
while len(buf) % 4: buf.append(0)
g.update(buffers=[{'byteLength': len(buf)}], bufferViews=vistas, accessors=acc)
j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
with open(salida, 'wb') as f:
    f.write(b'glTF' + (2).to_bytes(4, 'little') + (28 + len(j) + len(buf)).to_bytes(4, 'little'))
    f.write(len(j).to_bytes(4, 'little') + b'JSON' + j + len(buf).to_bytes(4, 'little') + b'BIN\0' + buf)
print(salida, len(buf) // 1024, 'kB', sum(len(f) for q in geo.values() for z in q.values() for *_, f in z), 'triángulos')

"""Añade a models/mies.glb la animación `despiece` (0 s montado, 1,8 s separado): los pilares salen de las muescas y las baldas se separan en altura.
Uso: gltf-transform copy + dequantize del GLB, python3 despiece.py <entrada.glb> <salida.glb>, y gltf-transform meshopt."""
import json, struct, sys, numpy as np
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); buf = bytearray(b[28 + n:])
OFF = {'balda_1': (0, .09, 0), 'balda_2': (0, .17, 0), 'balda_3': (0, .25, 0),       # metros; la base se queda apoyada
       'viga_1': (-.28, .12, .24), 'viga_2': (.28, .12, .24), 'viga_3': (.17, .12, -.32), 'viga_4': (-.17, .12, -.32)}
g['animations'] = [a for a in g['animations'] if a['name'] != 'despiece']
def put(a, typ):
    a = np.asarray(a, '<f4'); buf.extend(b'\0' * (-len(buf) % 4)); g['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes}); buf.extend(a.tobytes())
    g['accessors'].append({'bufferView': len(g['bufferViews']) - 1, 'componentType': 5126, 'count': len(a), 'type': typ, 'min': np.atleast_1d(a.min(0)).tolist(), 'max': np.atleast_1d(a.max(0)).tolist()}); return len(g['accessors']) - 1
T = np.linspace(0, 1.8, 19); S, C = [], []
for i, x in enumerate(g['nodes']):
    if x.get('name') not in OFF: continue
    t0 = .5 if x['name'].startswith('ba') else 0.                                   # primero los pilares, luego las baldas
    u = np.clip((T - t0) / 1.3, 0, 1); e = u * u * (3 - 2 * u); p = np.array(x.get('translation', (0, 0, 0)))
    S.append({'input': put(T, 'SCALAR'), 'output': put(p + np.outer(e, OFF[x['name']]), 'VEC3'), 'interpolation': 'LINEAR'}); C.append({'sampler': len(S) - 1, 'target': {'node': i, 'path': 'translation'}})
g['animations'].append({'name': 'despiece', 'samplers': S, 'channels': C}); buf += b'\0' * (-len(buf) % 4); g['buffers'][0]['byteLength'] = len(buf)
j = json.dumps(g).encode(); j += b' ' * (-len(j) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
print(len(C), 'piezas animadas')

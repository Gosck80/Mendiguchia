import json, numpy as np, sys
from PIL import Image
T = json.load(open('tris.json'))
z0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
segs = []
for name in ('brazos_back', 'Apoyos_back', 'LUZ_CONTORNO', 'Cylinder003'):
    a = np.array(T[name])  # (n,3,3)
    d = a[:, :, 2] - z0
    for tri, dd in zip(a, d):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dd[i] > 0) != (dd[j] > 0):
                t = dd[i] / (dd[i] - dd[j]); pts.append(tri[i] + t * (tri[j] - tri[i]))
        if len(pts) == 2: segs.append((pts[0][:2], pts[1][:2], name))
S = np.array([[s[0][0], s[0][1], s[1][0], s[1][1]] for s in segs])
print(len(segs), 'x', S[:, [0, 2]].min().round(3), S[:, [0, 2]].max().round(3), 'y', S[:, [1, 3]].min().round(3), S[:, [1, 3]].max().round(3))
np.save('segs.npy', S)
# vista rápida
W = 1200; x0, x1, y0, y1 = -0.3, 0.33, 0.38, 0.56
im = Image.new('L', (W, int(W * (y1 - y0) / (x1 - x0))), 0)
from PIL import ImageDraw
d = ImageDraw.Draw(im)
f = lambda x, y: ((x - x0) / (x1 - x0) * W, (y1 - y) / (y1 - y0) * im.height)
for s in S: d.line([f(s[0], s[1]), f(s[2], s[3])], fill=255)
im.save('/tmp/slice.png')

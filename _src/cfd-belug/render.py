# Fotogramas del CFD: vorticidad en color (naranja / gris frío sobre negro) y partículas trazadoras que siguen el flujo.
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
U = np.load('U.npy').astype(np.float32); solid = np.load('solid.npy')
from scipy import ndimage
solid_v = ndimage.binary_fill_holes(ndimage.binary_closing(solid, iterations=3))
N, NY, NX, _ = U.shape
OUT = sys.argv[1]; W, H = 1280, 640; sx, sy = W / NX, H / NY
bg = np.array([11, 12, 13], np.float32); hot = np.array([255, 77, 26], np.float32); cold = np.array([150, 185, 215], np.float32)
rng = np.random.default_rng(3)
NP = 2600
px = rng.uniform(4, NX, NP); py = rng.uniform(0, NY, NP); age = rng.uniform(0, 1, NP)
def samp(u, x, y):
    x = np.clip(x, 0, NX - 1.001); y = np.clip(y, 0, NY - 1.001); i = x.astype(int); j = y.astype(int); fx = x - i; fy = y - j
    return (u[j, i] * (1 - fx) * (1 - fy) + u[j, i + 1] * fx * (1 - fy) + u[j + 1, i] * (1 - fx) * fy + u[j + 1, i + 1] * fx * fy)
body = Image.fromarray((solid_v[::-1] * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6))
bodyA = np.asarray(body, np.float32)[..., None] / 255
EVERY = 14; DT = EVERY * 1.0      # pasos de red entre fotogramas
for _ in range(0):
    pass
for n in range(N):
    ux, uy = U[n, ..., 0], U[n, ..., 1]
    ux = ux.copy(); uy = uy.copy(); ux[:, :4] = ux[:, 4:5]; uy[:, :4] = uy[:, 4:5]
    wz = (np.roll(uy, -1, 1) - np.roll(uy, 1, 1)) - (np.roll(ux, -1, 0) - np.roll(ux, 1, 0)); wz[solid] = 0
    v = np.clip(wz / 0.03, -1, 1)[::-1]
    a = np.abs(v)[..., None] ** .8
    col = bg + a * np.where(v[..., None] > 0, hot - bg, cold - bg) * .85
    img = Image.fromarray(col.astype(np.uint8)).resize((W, H), Image.BICUBIC)
    # partículas: trazo de su recorrido en este fotograma
    d = ImageDraw.Draw(img, 'RGBA')
    for sub in range(2):
        vx = samp(ux, px, py); vy = samp(uy, px, py)
        nx_, ny_ = px + vx * DT / 2, py + vy * DT / 2
        ex, ey = px + vx * DT * 1.6, py + vy * DT * 1.6
        for x0, y0, x1, y1, ag in zip(px, py, nx_, ny_, age):
            al = int(110 * min(1, ag * 12, (1 - ag) * 6))
            pass
        if sub == 0:
            for x0, y0, x1, y1, ag in zip(px, py, ex, ey, age):
                al = int(120 * min(1, ag * 12, (1 - ag) * 6)); d.line([(x0 * sx, H - y0 * sy), (x1 * sx, H - y1 * sy)], fill=(245, 245, 245, al), width=1)
        px, py = nx_, ny_
    age += .0022
    dead = (px > NX - 1) | (px < 0) | (py < 0) | (py > NY - 1) | (age > 1) | solid[np.clip(py.astype(int), 0, NY - 1), np.clip(px.astype(int), 0, NX - 1)]
    k = dead.sum(); px[dead] = rng.uniform(4, 30, k); py[dead] = rng.uniform(0, NY, k); age[dead] = 0
    a = np.asarray(img, np.float32); body_col = np.array([236, 237, 238], np.float32)
    a = a * (1 - bodyA) + body_col * bodyA
    Image.fromarray(a.astype(np.uint8)).save(f'{OUT}/c{n:04d}.jpg', quality=92)
print('ok', N)

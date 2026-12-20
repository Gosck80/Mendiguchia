# Lattice Boltzmann D2Q9 (BGK) alrededor del perfil lateral de BeluG-04 (sección en el plano de simetría).
# 2D y a Reynolds reducido: sirve para ver el patrón cualitativo (desprendimiento, estela), no para dar cifras.
import numpy as np, sys, time
NX, NY = 640, 320
U0, TAU = 0.09, 0.54
PITCH = np.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 12)
S = np.load('segs.npy')
# sección → máscara: escala para que el cuerpo mida 170 celdas, girado con el morro hacia abajo
cx, cy = (S[:, [0, 2]].min() + S[:, [0, 2]].max()) / 2, (S[:, [1, 3]].min() + S[:, [1, 3]].max()) / 2
L = S[:, [0, 2]].max() - S[:, [0, 2]].min(); k = 170 / L
def tr(x, y):
    x, y = (x - cx) * k, (y - cy) * k
    # flujo de izquierda a derecha: el morro (x<0 en el modelo) mira a la izquierda; morro abajo = giro horario
    c, s = np.cos(-PITCH), np.sin(-PITCH)
    return 200 + c * x + s * y, NY / 2 + (-s * x + c * y)
X1, Y1 = tr(S[:, 0], S[:, 1]); X2, Y2 = tr(S[:, 2], S[:, 3])
solid = np.zeros((NY, NX), bool)
for j in range(NY):
    yj = j + .5
    m = (np.minimum(Y1, Y2) <= yj) & (np.maximum(Y1, Y2) > yj)
    xs = np.sort(X1[m] + (yj - Y1[m]) / (Y2[m] - Y1[m]) * (X2[m] - X1[m]))
    for a, b in zip(xs[0::2], xs[1::2]): solid[j, int(np.ceil(a - .5)):int(np.floor(b - .5)) + 1] = True
np.save('solid.npy', solid); print('celdas sólidas', solid.sum())
c = np.array([[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1], [1, 1], [-1, 1], [-1, -1], [1, -1]])
w = np.array([4/9] + [1/9] * 4 + [1/36] * 4); opp = [0, 3, 4, 1, 2, 7, 8, 5, 6]
def feq(rho, ux, uy):
    cu = 3 * (c[:, 0, None, None] * ux + c[:, 1, None, None] * uy)
    return rho * w[:, None, None] * (1 + cu + .5 * cu * cu - 1.5 * (ux * ux + uy * uy))
rho = np.ones((NY, NX)); ux = np.full((NY, NX), U0); uy = np.zeros((NY, NX))
uy += 1e-3 * np.sin(np.arange(NX) / NX * 6.28)[None, :]   # pequeña perturbación para que arranque el desprendimiento
f = feq(rho, ux, uy); fin = feq(np.ones((NY, 1)), np.full((NY, 1), U0), np.zeros((NY, 1)))
def step():
    global f, rho, ux, uy
    rho = f.sum(0); ux = (f * c[:, 0, None, None]).sum(0) / rho; uy = (f * c[:, 1, None, None]).sum(0) / rho
    ux[solid] = 0; uy[solid] = 0
    fo = f - (f - feq(rho, ux, uy)) / TAU
    fo[:, solid] = f[opp][:, solid]                      # rebote en el cuerpo
    for i in range(9): f[i] = np.roll(np.roll(fo[i], c[i, 0], 1), c[i, 1], 0)
    f[:, :, 0] = fin[:, :, 0]; f[:, :, -1] = f[:, :, -2]   # entrada uniforme, salida libre
WARM, N, EVERY = int(sys.argv[2]) if len(sys.argv) > 2 else 7000, int(sys.argv[3]) if len(sys.argv) > 3 else 240, int(sys.argv[4]) if len(sys.argv) > 4 else 14
t = time.time()
for s in range(WARM): step()
print('calentamiento', round(time.time() - t), 's', 'umax', np.hypot(ux, uy).max().round(3))
U = np.zeros((N, NY, NX, 2), np.float16)
for n in range(N):
    for s in range(EVERY): step()
    U[n, ..., 0] = ux; U[n, ..., 1] = uy
np.save('U.npy', U); print('ok', round(time.time() - t), 's', 'nan', np.isnan(ux).any())

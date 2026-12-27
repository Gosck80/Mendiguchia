"""Prepara img/origon-*.jpg y .webp.

Uso: python3 imagenes.py <renders finales> <renders explosionados> <planos a 220 ppp> <capturas del gemelo> <F05_anclaje_secuencia.png>
Los planos se recortan sin cajetín (lleva nombres de compañeros).
"""
import os, sys
from PIL import Image, ImageOps

R, X, P, G, F05 = sys.argv[1:6]
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'img')


def abre(f):
    im = Image.open(f)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b
    return im.convert('RGB')


def guarda(n, im, w, q=84):
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(f'{DEST}/origon-{n}.jpg', quality=q, progressive=True)
    im.save(f'{DEST}/origon-{n}.webp', quality=q - 4, method=6)
    print(n, *im.size, os.path.getsize(f'{DEST}/origon-{n}.webp') // 1024, 'kB')


guarda('01', abre(f'{R}/P28_puestos_trabajo.png'), 1920)
for i, k in enumerate(('mesa_gigante', 'dos_reuniones', 'hexagonos_corro', 'puestos_trabajo', 'mixto', 'mesas_altas'), 1):
    guarda(f'config-{i}', abre(f'{R}/P11_config_{k}.png'), 1100)
for i, k in enumerate(('1_saliendo', '2_pasillo', '3_desplegandose', '4_anclada'), 1):
    guarda(f'silla-{i}', abre(f'{R}/P_ALM_{k}.png'), 1400)
guarda('base', abre(f'{R}/P06_sillon_suelo.png'), 1800)
s = abre(F05)
for i, x in enumerate((0, 615, 1230), 1):
    guarda(f'anclaje-{i}', s.crop((x, 0, x + 575, 700)), 575, 90)
for n, h, c, w in (('plano-base', '106', (440, 190, 3535, 2137), 2000), ('plano-anclaje', '126', (300, 230, 3540, 2137), 1800),
                   ('plano-columna', '133', (290, 270, 3535, 2137), 1800),
                   ('plano-suelo', '040', (880, 170, 2890, 1590), 1500), ('plano-almacen', '061', (880, 170, 2890, 1590), 1500)):
    guarda(n, abre(f'{P}/hp-{h}.png').crop(c), w, 88)
guarda('explosion-coche', abre(f'{X}/_3000px/E00_coche_explosionado_fases_v2.png'), 2000)
guarda('explosion-suelo', abre(f'{X}/E01_suelo_capas_S1-S7_v3.png'), 1500)
guarda('explosion-carril', abre(f'{X}/E02_carril_calzos_omega_tornilleria.png'), 1500)
guarda('gemelo-interior', abre(f'{G}/amb.png'), 1920, 88)
guarda('gemelo-sensores', abre(f'{G}/sens.png'), 1920, 88)
# Cambio de escena en planta: cuatro instantes apilados
t = [abre(f'{G}/{n}.png').crop((20, 8, 2180, 272)) for n in ('p0', 'p2', 'p5', 'p9')]
c = Image.new('RGB', (t[0].width + 80, (t[0].height + 40) * 4 + 40), (17, 21, 31))
for i, a in enumerate(t): c.paste(a, (40, 40 + i * (a.height + 40)))
guarda('gemelo-cambio', c, 1920, 86)

"""Recorta las capturas de CATIA (fondo blanco) a la proporción pedida y las guarda en img/ como JPG. Uso: python3 imagenes.py <carpeta con los TIFF> [<carpeta con las capturas de proceso>]"""
import sys, pathlib, numpy as np
from PIL import Image
D = pathlib.Path(sys.argv[1]); IMG = pathlib.Path(__file__).resolve().parents[2] / 'img'
# destino: (captura, ancho, alto, encuadrar la pieza)
L = {'cebra-morro': ('01_cebra_morro_tres_cuartos_H', 1600, 1000, 1), 'cebra-cola': ('04_cebra_cola_tres_cuartos_V', 1600, 1000, 1),
     'carcasa': ('12_carcasa_dos_mitades', 1600, 1000, 1), 'abajo': ('14_conjunto_vista_inferior', 1600, 1000, 1), 'opticas': ('15_opticas_y_tornillos_base', 2100, 1181, 0), 'puertos': ('17_trasera_usb_boton_carga', 1600, 900, 0),
     'puertos-tapa': ('16_trasera_puertos_con_tapa', 1600, 900, 0), 'abierta': ('18_carcasa_abierta_68', 1600, 1000, 1), 'bateria': ('19_carcasa_abierta_bateria_fuera', 1600, 1000, 0), 'bisagra': ('20_detalle_bisagra', 1600, 900, 0), 'interior-izq': ('21_interior_izquierda', 1600, 900, 0), 'interior-der': ('22_interior_derecha', 1600, 900, 0),
     'brazos': ('23_brazos_separados', 1600, 1000, 1), 'conector': ('25_brazo_conector_y_espiga', 1600, 900, 0), 'tornilleria': ('32_brazo_tornilleria', 1600, 1000, 1), 'union': ('33_corte_union_longitudinal', 2100, 1181, 0),
     'soporte': ('35_corte_soporte_motor', 1600, 1000, 1), 'corte-anillo': ('36_corte_anillo_costado', 1600, 1000, 0)}
for n, (f, w, h, enc) in L.items():
    im = Image.open(next(D.rglob(f + '.tif'))).convert('RGB'); W, H = im.size
    if enc:
        g = np.asarray(im.convert('L')) < 250; ys, xs = np.where(g.any(1))[0], np.where(g.any(0))[0]; x0, x1, y0, y1 = xs[0], xs[-1], ys[0], ys[-1]
        cw = max((x1 - x0) * 1.12, (y1 - y0) * 1.12 * w / h); ch = cw * h / w; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; box = [round(v) for v in (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)]
        o = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), 'white'); o.paste(im, (-box[0], -box[1])); im = o      # fondo blanco si el encuadre sale de la captura
    else:
        ch = min(H, round(W * h / w)); cw = min(W, round(H * w / h)); im = im.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2))
    im.resize((w, h), Image.LANCZOS).save(IMG / f'belug-{n}.jpg', quality=88, optimize=True)

# Capturas de proceso con el árbol: python3 imagenes.py <TIFF> <carpeta con las PNG 108 a 151>. Se quita el margen derecho vacío; el árbol queda a su tamaño.
if len(sys.argv) > 2:
    for n in (108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 127, 128, 129, 130, 132, 133, 134, 135, 136, *range(142, 152)):
        im = Image.open(next(pathlib.Path(sys.argv[2]).rglob(f'{n}_*.png'))).convert('RGB')
        if n < 142 and n not in (123, 124): im = im.crop((0, 0, 1500, im.height))                  # la hélice y las del v7 ocupan todo el ancho
        im.save(IMG / f'belug-catia-{n}.jpg', quality=90, subsampling=0, optimize=True)

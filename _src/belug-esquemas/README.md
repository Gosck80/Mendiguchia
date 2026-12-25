# Esquemas de la página de BeluG-04

`python3 esquemas.py` genera `img/belug-solape.svg` (solape del anillo opal con la carcasa, a escala con sus cotas y geometría simplificada)
e `img/belug-alturas.svg` (altura y huella de foto a 15 y 120 m, a la misma escala: 5 px = 1 m, campo de 66 x 52°; el dron no está a escala).
Las etiquetas están en data.json, en los `points` de cada bloque.

`img/belug-envergadura.svg`: planta simplificada y a escala con 300, 360 y 450 mm entre motores opuestos y hélices de 153 mm. La dirección de los brazos sale del STEP.

`mallas.py` saca las mallas y normales del STEP (una por pieza, con los nombres que espera `modelo.py`). Los tornillos se sustituyen por ISO 4762 limpios en su sitio, con `tornillo()`.

`modelo.py` monta `models/belug.glb` con la animación `despiece` a partir del STEP del proyecto BeluG, y después se comprime con `gltf-transform meshopt`. No lleva los componentes sin decidir. Las hélices y las cámaras no vienen en el STEP: las genera `helice_y_camaras.py` con la geometría de la escena de renders de BeluG.

# Esquemas de la página de BeluG-04

`python3 esquemas.py` genera `img/belug-solape.svg` (solape del anillo opal con la carcasa, a escala con sus cotas y geometría simplificada)
e `img/belug-alturas.svg` (altura y huella de foto a 15 y 120 m, a la misma escala: 5 px = 1 m, campo de 66 x 52°; el dron no está a escala).
Las etiquetas están en data.json, en los `points` de cada bloque.

`img/belug-envergadura.svg`: planta simplificada y a escala con 300, 360 y 450 mm entre motores opuestos y hélices de 178 mm (7″). La dirección de los brazos sale del STEP.

`mallas.py <conjunto v7.stp> v7.pkl` saca las mallas y normales del STEP, separadas por sólido y color.

`modelo.py <carpeta con v7.pkl> belug.glb` monta `models/belug.glb` con la animación `despiece`, y después se comprime con `gltf-transform meshopt`. Las palas se rehacen por secciones y los tornillos ISO 4762 se regeneran, para que se vean limpios. `helice_y_camaras.py` queda solo por `tornillo()` y utilidades: hélices y cámaras ya vienen en el STEP v7. La cámara de mapeo del STEP es una Camera Module 3 que hace de sustituta de la AI Camera propuesta (mismos taladros).

`imagenes.py <carpeta con los TIFF> ` recorta las capturas de CATIA y las guarda en `img/`.

Vistas del visor (`model.modes` en data.json): la animación `despiece` lleva tres tramos que empiezan montados: despiece (0,3-2 s), carcasa (6-7,4 s) y electrónica (8-10 s). `modelo.py` escribe el centro de cada componente en la vista de electrónica, que es lo que va en `model.labels`. Las piezas que no trae el STEP (Raspberry Pi, XT30, JST, conector central, botón y tiras de luz) son volúmenes simples con las medidas del proyecto BeluG; no usar mallas de terceros. El giro de la biela de la bisagra (85°) está estimado para que la carcasa no toque el anillo; el de la carcasa (68°) es dato.

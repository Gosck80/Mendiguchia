# Esquema de flujo de BeluG-04

Ilustración, no simulación: 8 líneas de corriente dibujadas alrededor de la sección del cuerpo en su plano de simetría (morro recto), con estela y cinco marcas numeradas; las notas de cada marca están en data.json (band.notes), animadas con CSS dentro del propio SVG.

1. `node tris.mjs models/belug.glb tris.json`
2. `python slice.py 0` → segs.npy
3. `python outline.py` → outline.json
4. `python flujo.py` → img/belug-flujo.svg

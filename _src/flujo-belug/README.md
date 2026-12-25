# Esquema de flujo de BeluG-04

Ilustración, no simulación: 8 líneas de corriente dibujadas alrededor del perfil lateral (cabezal, base y cápsula frontal), con estela y cinco marcas numeradas; las notas de cada marca están en data.json (band.notes), animadas con CSS dentro del propio SVG.

1. `python perfil.py <carpeta con las mallas del STEP> outline.json`
2. `python flujo.py outline.json ../../img/belug-flujo.svg` (imprime las posiciones de las notas)

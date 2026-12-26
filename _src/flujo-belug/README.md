# Flujo en planta de BeluG-04

Ocho líneas de corriente alrededor del cabezal visto desde arriba, calculadas con flujo potencial 2D (sin viscosidad, sin hélices ni brazos). La estela es un supuesto dibujado, no un resultado. No es un CFD: no da arrastre ni valores de presión publicables. Las notas están en data.json (band.notes) y la animación es CSS dentro del SVG.

1. `python3 planta.py <carpeta con las mallas de belug-esquemas/mallas.py> planta.json`
2. `python3 flujo.py planta.json ../../img/belug-flujo.svg` (imprime las posiciones de las notas)

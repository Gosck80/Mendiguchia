# CFD 2D de BeluG-04

Simulación Lattice Boltzmann D2Q9 (BGK) del perfil lateral del cuerpo: la sección del modelo en su plano de simetría, con el morro 12° abajo.
Es 2D y a Reynolds reducido (≈ 1000, frente a ≈ 3·10⁵ en vuelo real): muestra el patrón cualitativo de desprendimiento y estela, no da cifras de resistencia.

1. `node tris.mjs models/belug.glb tris.json` (triángulos en coordenadas de mundo; necesita @gltf-transform).
2. `python slice.py 0` → `segs.npy` (sección en z = 0).
3. `python lbm.py 12 7000 240 14` → `U.npy` (≈ 7 min en 4 núcleos).
4. `python render.py fotogramas` → vorticidad (naranja/gris) y partículas trazadoras.
5. Bucle con fundido de 30 fotogramas y `ffmpeg … -crf 27` → `img/belug-cfd.mp4`.

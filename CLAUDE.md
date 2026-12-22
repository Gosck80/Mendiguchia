# Web de proyectos de Óscar

Sitio estático bilingüe en Vercel, sin paso de build: se publica lo que hay en el repo, salvo lo listado en `.vercelignore`. Estructura y detalles en `README.md`.

## Qué se edita y qué se genera

- Textos, imágenes y modelos de cada proyecto: `_src/data.json` (bloques `es` y `en`; cambia los dos).
- Diseño, animaciones y portada: `_src/lux_tpl.html`. Cabeceras, SEO y rutas: `_src/build.py`.
- `index.html`, `es/`, `projects/`, `proyectos/` y `sitemap.xml` son generados: no los edites a mano, el siguiente build los sobrescribe.
- `zaiclopcontrol/index.html` es la app de control del robot. Se edita directamente, no pasa por el build y tiene estilo propio, separado de la web.

## Regenerar

Desde la raíz, con Python 3 y Node: `python3 _src/build.py .`

Incluye en el commit las páginas regeneradas. Sin cambios en `_src` ni en los recursos, el build solo debe tocar la fecha de `sitemap.xml`.

## A tener en cuenta

- `/img`, `/models` y `/assets/vendor` se cachean un año. El build añade `?v=<hash>`; tras sustituir un archivo hay que regenerar.
- Si existe un `.webp` con el mismo nombre que el `.jpg`, el build usa el `.webp`: actualiza ambos.
- Si cambia el slug de un proyecto, añade la redirección en `vercel.json`.
- El número de proyectos está escrito en el texto `DESC` de `build.py`.
- Cifras y datos técnicos: solo los que haya dado Óscar.

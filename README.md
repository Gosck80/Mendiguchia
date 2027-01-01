# Web de proyectos · Óscar Ramón Mendiguchía

Sitio estático en inglés (`/`, `/projects/<slug>`, idioma por defecto) y español (`/es`, `/proyectos/<slug>`). Sin paso de build en Vercel: lo que hay en esta carpeta es lo que se publica.

## Estructura

```
index.html, proyectos/*.html   páginas publicadas (generadas)
models/                        modelos 3D (.glb)
img/                           imágenes
assets/favicon.svg             icono
assets/app.js                  datos y código, comunes a todas las páginas (generado)
_src/                          plantilla, datos y generador (no se publica)
```

Cada proyecto tiene su URL (`/proyectos/<slug>`), con su título, descripción y texto indexable.
La navegación entre páginas se hace sin recargar (History API).

## Editar textos o proyectos

- Textos, imágenes y modelos de cada proyecto: `_src/data.json`.
- Diseño, animaciones y textos de la portada: `_src/lux_tpl.html`.

Después de editar, regenera las páginas desde la raíz del repo:

```
python3 _src/build.py .
```

Necesita Node.js instalado: `_src/ssr.js` renderiza el HTML de cada página con las mismas funciones que el navegador, para que el contenido se lea sin JavaScript.

## Casos

Los proyectos con campo `caso` en `_src/data.json` salen como casos completos en la portada (problema, restricciones, decisión clave, alternativa descartada, iteración, validación, aprendizaje); los demás, como fichas breves. Los campos vacíos no se muestran.

El generador añade `?v=<hash>` a cada imagen y modelo, porque `/img` y `/models` se cachean un año.

## Rendimiento

- El HTML sale con el contenido y los scripts van diferidos. La animación de entrada de la primera carga es CSS (`data-first`).
- El visor 3D y su modelo se piden con el primer gesto o al verse en pantalla.
- `_src/imagenes-moviles.json` lista las portadas con versión de 800 px (`img/*-800.webp`): al cambiar una portada, rehacer su versión pequeña.
- `_src/anchos.json` guarda el ancho de los títulos; se regenera con `_src/anchos.js` al añadir un proyecto.

## Redirecciones

El botón EN/ES de la cabecera lleva a la misma página en el otro idioma. Las antiguas direcciones `/en/...` redirigen a las inglesas sin prefijo.

# Web de proyectos · Óscar Ramón Mendiguchía

Sitio estático en inglés (`/`, `/projects/<slug>`, idioma por defecto) y español (`/es`, `/proyectos/<slug>`). Sin paso de build en Vercel: lo que hay en esta carpeta es lo que se publica.

## Estructura

```
index.html, proyectos/*.html   páginas publicadas (generadas)
models/                        modelos 3D (.glb)
img/                           imágenes
assets/favicon.svg             icono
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

## Redirecciones

El botón EN/ES de la cabecera lleva a la misma página en el otro idioma. Las antiguas direcciones `/en/...` redirigen a las inglesas sin prefijo.

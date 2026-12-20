# Vídeo de vuelo de BeluG-04

Escena en three.js (`index.html`): campo, valla y árboles que pasan a 26 m/s, dron con las hélices girando y desenfoque de movimiento real (10 subfotogramas por fotograma). El bucle dura 6 s y cierra sin salto.

1. Copia `models/belug.glb` como `drone.glb` y `node_modules` con `three@0.170.0` junto a `index.html`, y sírvelo en `http://127.0.0.1:8124`.
2. `python grabar.py "w=1440&h=720&sub=10" fotogramas 0:180` (Playwright + Chrome).
3. `ffmpeg -framerate 30 -i fotogramas/f%04d.jpg -vf scale=1280:640 -c:v libx264 -preset veryslow -crf 28 -pix_fmt yuv420p -movflags +faststart -an img/belug-vuelo.mp4`

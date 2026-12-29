#!/bin/sh
# Uso: generar.sh <carpeta con estatico.glb, dinamico.glb y suelo.glb sacados de GemeloDigital/interfaz/modelo.js>
# Con esbuild y gltf-transform en el PATH y NODE_PATH apuntando a node_modules. Empaqueta el visor y prepara sus modelos. Necesita: npm i three@0.160.0 esbuild @gltf-transform/cli
set -e
cd "$(dirname "$0")"; M=../../../models; T=$(mktemp -d)
esbuild interior.js --bundle --minify --format=esm --legal-comments=eof --outfile=../../../assets/vendor/origonInterior.js
cp "$1/estatico.glb" $M/origon-interior.glb; cp "$1/dinamico.glb" $M/origon-mobiliario.glb
gltf-transform weld "$1/suelo.glb" "$T/a.glb"; gltf-transform simplify "$T/a.glb" "$T/b.glb" --ratio 0.05 --error 0.0002
gltf-transform meshopt "$T/b.glb" $M/origon-suelo.glb

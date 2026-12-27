#!/bin/sh
# Uso: generar.sh <carpeta planos_step con ensamblaje.json> <carpeta con los .glb de cada STEP>
set -e
cd "$(dirname "$0")"; T=$(mktemp -d)
python3 modelo.py "$1" "$2" "$T/a.glb"
npx -y @gltf-transform/cli weld "$T/a.glb" "$T/b.glb"
npx -y @gltf-transform/cli meshopt "$T/b.glb" ../../models/origon.glb

import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs';
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(process.argv[2]);
const out = {};
for (const n of doc.getRoot().listNodes()) { const m = n.getMesh(); if (!m) continue; const M = n.getWorldMatrix(); const tris = [];
  for (const p of m.listPrimitives()) { const P = p.getAttribute('POSITION'), I = p.getIndices(); const v = [];
    for (let i = 0; i < P.getCount(); i++) { const a = P.getElement(i, []); v.push([M[0]*a[0]+M[4]*a[1]+M[8]*a[2]+M[12], M[1]*a[0]+M[5]*a[1]+M[9]*a[2]+M[13], M[2]*a[0]+M[6]*a[1]+M[10]*a[2]+M[14]]); }
    const n = I ? I.getCount() : v.length; for (let k = 0; k < n; k += 3) tris.push([0,1,2].map(j => v[I ? I.getScalar(k+j) : k+j])); }
  out[n.getName()] = tris; }
fs.writeFileSync(process.argv[3], JSON.stringify(out)); console.log(Object.keys(out).map(k => k + ':' + out[k].length).join(' '));

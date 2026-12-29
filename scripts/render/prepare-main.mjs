// Главный кран: раскладывает 474 детали по подвижным узлам, красит и сжимает.
import { NodeIO, Document } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { getBounds, join, weld, simplify, dedup, prune, meshopt, transformMesh } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder } from 'meshoptimizer';
await MeshoptSimplifier.ready; await MeshoptEncoder.ready;
const [,, src, out] = process.argv;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(src);
const root = doc.getRoot(), scene = root.listScenes()[0];
const lin = (h) => [1, 3, 5].map((i) => (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2).concat(1);
const mat = (n, c, r, m = 0, a = 1) => { const x = doc.createMaterial(n).setBaseColorFactor([...lin(c).slice(0, 3), a]).setRoughnessFactor(r).setMetallicFactor(m).setDoubleSided(true); if (a < 1) x.setAlphaMode('BLEND'); return x; };
const M = { paint: mat('paint', '#f5a800', .38), dark: mat('dark', '#23262d', .7), steel: mat('steel', '#8d95a1', .45, .5), chassis: mat('chassis', '#4a505b', .6, .2), tyre: mat('tyre', '#17181b', .92), rim: mat('rim', '#c3c8cf', .4, .4), glass: mat('glass', '#10161f', .08, .3), seat: mat('seat', '#2b2e36', .9), light: mat('light', '#fff6dc', .2), red: mat('red', '#c4252b', .5) };
const PIV = { boom: [0.1, 5.5, 9.6], cyl: [0.1, 4.1, 4.5], hook: [0.1, 2.9, -15.5] };
const S = 0.3; // длина 32,9 → ~9,9 единиц
const nodes = {};
const node = (n, p = [0, 0, 0]) => (nodes[n] ??= doc.createNode(n).setTranslation(p));
const items = [];
scene.traverse((o) => { if (o.getMesh()) items.push(o); });
items.forEach((o, i) => {
  const b = getBounds(o), [x0, y0, z0] = b.min, [x1, y1, z1] = b.max;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2, tri = o.getMesh().listPrimitives()[0].getIndices().getCount() / 3;
  let g, m;
  const wheel = tri === 3288 && y0 < .1;
  if (wheel) { g = `wheel${i}`; node(g, [cx, cy, cz]); }
  else if (z1 < -13.9 && y1 < 7.2 && y0 > 1.2 && y0 < 3.2 && Math.abs(cx - .1) < .6 && z0 < -14.3 && z0 > -16.3) g = [46, 47, 48].includes(i) ? null : 'hook';
  else if ([46, 47, 48].includes(i)) g = null;
  else if (i === 125) g = 'cyl';
  else if ([210, 400, 401, 402, 403, 452, 453, 465].includes(i)) g = 'boom';
  else if ([340, 341, 342, 343, 363, 366, 367, 371, 375].includes(i)) g = 'chassis'; // поручни капота, а не стрелы
  else if (y0 > 4.95 && z0 < -15.2 && Math.abs(cx - .1) < 1.7) g = 'tip';
  else if (i === 198 || (y0 > 4.55 && z1 < 11.2 && Math.abs(cx - .1) < 1.75 && z0 < 3.9 && z1 < 11)) g = 'boom';
  else if (y0 > 3.65 && z0 > 4) g = 'turret';
  else if (y0 > 4.4 && Math.abs(cx - .1) < 2 && z0 > 3) g = 'turret';
  else if (z1 < -10.7) g = 'cab';
  else g = 'chassis';
  if (!g) { console.log('drop', i); return; }
  const thin = Math.min(x1 - x0, y1 - y0, z1 - z0) < .12;
  if (wheel) m = 'tyre';
  else if ([198, 220, 223, 225, 242, 429, 382, 384, 267, 292].includes(i) || (g === 'turret' && [173, 264].includes(i))) m = 'paint';
  else if ([42, 43, 439].includes(i)) m = 'seat';
  else if ([284, 266].includes(i)) m = 'dark';
  else if ([197, 125, 2].includes(i)) m = 'steel';
  else if ([224, 99, 305].includes(i)) m = 'chassis';
  else if (g === 'hook') m = 'red';
  else m = thin ? 'dark' : g === 'boom' || g === 'chassis' ? 'chassis' : 'dark';
  if (process.env.HUE && !['paint','tyre'].includes(m)) m = 'red';
  const p = PIV[g] || (wheel ? [cx, cy, cz] : [0, 0, 0]);
  const parent = node(g, p);
  const mesh = o.getMesh().clone();
  for (const prim of mesh.listPrimitives()) { for (const s of prim.listSemantics()) { const a = prim.getAttribute(s).clone(); if (/TEXCOORD|COLOR|TANGENT/.test(s)) prim.setAttribute(s, null); else prim.setAttribute(s, a); } }
  const w = o.getWorldMatrix().slice(); w[12] -= p[0]; w[13] -= p[1]; w[14] -= p[2];
  transformMesh(mesh, w);
  const src0 = mesh.listPrimitives()[0];
  if (wheel) { // обод — отдельный материал по радиусу
    const pos = src0.getAttribute('POSITION'), ix = src0.getIndices().getArray(), t = [], r = [], v = [];
    for (let k = 0; k < ix.length; k += 3) { let R = 0; for (let j = 0; j < 3; j++) { pos.getElement(ix[k + j], v); R = Math.max(R, Math.hypot(v[1], v[2])); } (R < .8 ? r : t).push(ix[k], ix[k + 1], ix[k + 2]); }
    const A = (a) => doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(a)).setBuffer(root.listBuffers()[0]);
    const p2 = src0.clone().setIndices(A(r)).setMaterial(M.rim); src0.setIndices(A(t)).setMaterial(M.tyre); mesh.addPrimitive(p2);
  } else mesh.listPrimitives().forEach((q) => q.setMaterial(M[m]));
  parent.addChild(doc.createNode(`${g}_${i}`).setMesh(mesh));
});
scene.listChildren().forEach((c) => scene.removeChild(c));
const rig = doc.createNode('rig').setRotation([0, Math.SQRT1_2, 0, Math.SQRT1_2]).setScale([S, S, S]).setTranslation([0, 0, 0]);
Object.values(nodes).forEach((n) => rig.addChild(n)); scene.addChild(rig);
console.log(Object.entries(nodes).map(([k, n]) => k + ':' + n.listChildren().length).join(' '));
if (process.env.HI) { await doc.transform(prune(), join({ keepNamed: false, keepMeshes: false }), prune()); await new NodeIO().write(out, doc); process.exit(); }
// Без нормалей вершины склеиваются по позиции, и сетка упрощается; потом нормали считаются заново с изломом на 35°
const eachPrim = (f) => root.listMeshes().forEach((m) => m.listPrimitives().forEach(f));
eachPrim((p) => p.setAttribute('NORMAL', null));
const crease = Math.cos((35 * Math.PI) / 180);
const rebuildNormals = (p) => {
  const pos = p.getAttribute('POSITION'), P = pos.getArray(), ix = p.getIndices().getArray(), n = ix.length, F = new Float32Array(n), at = new Map();
  for (let k = 0; k < n; k += 3) {
    const [a, b, c] = [ix[k] * 3, ix[k + 1] * 3, ix[k + 2] * 3], u = [0, 1, 2].map((j) => P[b + j] - P[a + j]), v = [0, 1, 2].map((j) => P[c + j] - P[a + j]);
    F.set([u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], k);
    for (let j = 0; j < 3; j++) { const i = ix[k + j]; (at.get(i) || at.set(i, []).get(i)).push(k); }
  }
  const np = new Float32Array(n * 3), nn = new Float32Array(n * 3);
  for (let q = 0; q < n; q++) {
    const f = q - (q % 3), l = Math.hypot(F[f], F[f + 1], F[f + 2]) || 1, s = [0, 0, 0];
    for (const g of at.get(ix[q])) { const m = Math.hypot(F[g], F[g + 1], F[g + 2]) || 1; if ((F[f] * F[g] + F[f + 1] * F[g + 1] + F[f + 2] * F[g + 2]) / (l * m) >= crease) for (let j = 0; j < 3; j++) s[j] += F[g + j]; }
    const m = Math.hypot(...s) || 1;
    for (let j = 0; j < 3; j++) { np[q * 3 + j] = P[ix[q] * 3 + j]; nn[q * 3 + j] = s[j] / m; }
  }
  const buf = root.listBuffers()[0], acc = (a) => doc.createAccessor().setType('VEC3').setArray(a).setBuffer(buf);
  p.setAttribute('POSITION', acc(np)).setAttribute('NORMAL', acc(nn)).setIndices(null);
};
await doc.transform(prune(), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: .2, error: .004 }));
eachPrim(rebuildNormals);
await doc.transform(weld(), join({ keepNamed: false, keepMeshes: false }), dedup(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await io.write(out, doc);
let t = 0; root.listMeshes().forEach((m) => m.listPrimitives().forEach((p) => (t += p.getIndices().getCount() / 3)));
console.log('tris', t, 'nodes', root.listNodes().map((n) => n.getName()).join(','));

// Краны для карусели: node fleet.mjs <id> <вход.glb> <выход.glb>
// Поворачивает кабиной к −X, ставит на землю, приводит базу к длине около 10 единиц, упрощает и сжимает.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { getBounds, join, weld, simplify, dedup, prune, meshopt, metalRough, textureCompress, flatten } from '@gltf-transform/functions';
import { MeshoptSimplifier, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';
await MeshoptSimplifier.ready; await MeshoptEncoder.ready;
const CFG = {
  'at-160': { yaw: 180, base: [-14222, 35], ratio: .6, paint: { Object_3: ['#e9edf2', .4], Object_4: ['#e9edf2', .4], Object_5: ['#10161f', .1], Object_6: ['#10161f', .1], Object_7: ['#23262d', .7], Object_8: ['#f0a500', .45], Object_9: ['#1a1b1f', .9], Object_10: ['#2f3d5c', .5], Object_11: ['#23262d', .7], Object_12: ['#4a505b', .6], Object_13: ['#8d95a1', .45] } },
  'ltm-1060': { yaw: 180, base: [6723.3, 6732.7], ratio: .8 },
  'rt-30': { yaw: 0, drop: /^(typeMesh|LuffingTheBoom|Outriggers|polySurface30[34]_4)/, ratio: 1, size: 11 },
  'rt-40': { yaw: -90, ratio: .14, size: 12 },
};
const [,, id, src, out] = process.argv, c = CFG[id];
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(src), root = doc.getRoot(), scene = root.listScenes()[0];
root.listAnimations().forEach((a) => a.dispose());
if (c.drop) root.listNodes().filter((n) => c.drop.test(n.getName())).forEach((n) => { n.traverse((o) => o.setMesh(null)); });
const lin = (h) => [1, 3, 5].map((i) => (parseInt(h.slice(i, i + 2), 16) / 255) ** 2.2).concat(1);
if (c.paint) root.listNodes().forEach((n) => { const p = c.paint[n.getName()]; if (p) n.getMesh().listPrimitives().forEach((q) => q.setMaterial(doc.createMaterial(n.getName()).setBaseColorFactor(lin(p[0])).setRoughnessFactor(p[1]).setMetallicFactor(0).setDoubleSided(true))); });
await doc.transform(metalRough());
const skinned = root.listSkins().length > 0;
if (!skinned) {
  const wrap = doc.createNode('model'), a = (c.yaw * Math.PI) / 360;
  scene.listChildren().forEach((n) => { scene.removeChild(n); wrap.addChild(n); });
  let b = getBounds(wrap); wrap.setRotation([0, Math.sin(a), 0, Math.cos(a)]); scene.addChild(wrap);
  let r = getBounds(scene);
  const k = c.base ? 10 / (c.base[1] - c.base[0]) : c.size / (r.max[0] - r.min[0]);
  const cx = c.base ? (c.base[0] + c.base[1]) / 2 * Math.cos(a * 2) + (b.min[2] + b.max[2]) / 2 * Math.sin(a * 2) : (r.min[0] + r.max[0]) / 2;
  wrap.setScale([k, k, k]).setTranslation([-cx * k, -r.min[1] * k, -(r.min[2] + r.max[2]) / 2 * k]);
}
if (process.env.HI) { await doc.transform(prune()); await new NodeIO().registerExtensions(ALL_EXTENSIONS).write(out, doc); process.exit(); }
const steps = [prune(), weld()];
if (!skinned) steps.push(flatten(), join({ keepNamed: false, keepMeshes: false }), weld());
if (c.ratio < 1) steps.push(simplify({ simplifier: MeshoptSimplifier, ratio: c.ratio, error: .003 }));
steps.push(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [1024, 1024], quality: 82 }), dedup(), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await doc.transform(...steps);
await io.write(out, doc);
let t = 0; root.listMeshes().forEach((m) => m.listPrimitives().forEach((p) => (t += p.getIndices().getCount() / 3)));
const b = getBounds(scene); console.log(id, 'tris', Math.round(t), 'meshes', root.listMeshes().length, b.min.map((x) => +x.toFixed(2)), b.max.map((x) => +x.toFixed(2)));

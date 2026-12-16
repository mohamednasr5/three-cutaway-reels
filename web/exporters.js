import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { OBJExporter } from 'three/addons/exporters/OBJExporter.js';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';
import { resolvePreset } from './materials.js';
import { poseAt } from './scene.js';

const b64 = (buf) => { const u = new Uint8Array(buf); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };

/** tileable fbm height -> tangent-space normal map (real PNG texture for the exported materials) */
function bakeNormalMap(size = 256, cells = 8, strength = 3) {
  const per = cells, rnd = []; for (let i = 0; i < per * per * 4; i++) rnd.push(Math.random());
  let seed = 1337; const R = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const grid = (o) => { const g = []; for (let i = 0; i < (per << o) * (per << o); i++) g.push(R()); return g; };
  const octs = [0, 1, 2, 3].map((o) => ({ g: grid(o), n: per << o, a: 0.5 / (1 << o) }));
  const noise = (o, x, y) => { const n = o.n, fx = x * n, fy = y * n, ix = Math.floor(fx), iy = Math.floor(fy);
    let tx = fx - ix, ty = fy - iy; tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty);
    const q = (a, b) => o.g[((b % n + n) % n) * n + ((a % n + n) % n)];
    return (q(ix, iy) * (1 - tx) + q(ix + 1, iy) * tx) * (1 - ty) + (q(ix, iy + 1) * (1 - tx) + q(ix + 1, iy + 1) * tx) * ty; };
  const h = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) h[y * size + x] = octs.reduce((s, o) => s + o.a * noise(o, x / size, y / size), 0);
  const cv = document.createElement('canvas'); cv.width = cv.height = size; const ctx = cv.getContext('2d'), im = ctx.createImageData(size, size);
  const H = (x, y) => h[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const dx = (H(x + 1, y) - H(x - 1, y)) * strength * size / 16, dy = (H(x, y + 1) - H(x, y - 1)) * strength * size / 16;
    const l = Math.hypot(dx, dy, 1), i = (y * size + x) * 4;
    im.data[i] = (-dx / l * 0.5 + 0.5) * 255; im.data[i + 1] = (dy / l * 0.5 + 0.5) * 255; im.data[i + 2] = (1 / l * 0.5 + 0.5) * 255; im.data[i + 3] = 255;
  }
  ctx.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.NoColorSpace; t.name = 'normal_noise';
  return { tex: t, canvas: cv };
}

function exportMaterial(layer, shared) {
  const p = resolvePreset(layer.spec), L = layer.spec;
  const m = new THREE.MeshPhysicalMaterial({ name: L.id });
  m.color.setRGB(...p.color, THREE.LinearSRGBColorSpace);
  m.roughness = p.rough ?? 0.5; m.metalness = p.metal || 0; m.clearcoat = p.coat || 0; m.clearcoatRoughness = 0.12;
  if (p.sheen) { m.sheen = p.sheen; m.sheenRoughness = 0.5; m.sheenColor = new THREE.Color(1, 1, 1); }
  if (p.trans) { m.transmission = p.trans; m.ior = p.ior || 1.45; m.thickness = 0.3; }
  if (p.emit) { m.emissive.setRGB(...p.emit[0], THREE.LinearSRGBColorSpace); m.emissiveIntensity = p.emit[1]; }
  if (p.bump || p.ridges) {
    if (!shared.nm) shared.nm = bakeNormalMap();
    const t = shared.nm.tex; m.normalMap = t; m.normalScale.set(0.6, 0.6);
  }
  const shell = (L.ghost || 0) > 0 && (L.show || []).some(([a]) => a === 'hook');  // outer skin: export as see-through shell
  if (shell) { m.transparent = true; m.opacity = 0.22; m.depthWrite = false; }
  return m;
}

function exportGroup(S, reel, shared) {
  const root = new THREE.Group(); root.name = (reel.title || 'asset').replace(/\s+/g, '_');
  root.rotation.x = -Math.PI / 2;  // Z-up (reel space) -> Y-up (glTF)
  let tris = 0, verts = 0;
  for (const l of S.layers) {
    const o = l.obj.clone(true); o.visible = true; o.name = l.id;
    const mat = exportMaterial(l, shared);
    o.traverse((x) => { if (x.isMesh) {
      x.material = mat; x.visible = true; x.name = x.name || l.id;
      if (!x.geometry.attributes.uv) x.geometry.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(x.geometry.attributes.position.count * 2), 2));
      const g = x.geometry; verts += g.attributes.position.count; tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
    } });
    o.userData = { layer: l.id, material: l.spec.material, builder: l.spec.builder };
    root.add(o);
  }
  return { root, tris, verts };
}

function cameraClip(S, step = 0.1) {
  const cam = new THREE.PerspectiveCamera(40, S.W / S.H, 0.05, 500); cam.name = 'Camera'; cam.up.set(0, 0, 1);
  const times = [], pos = [], quat = [], total = S.tl.total;
  for (let t = 0; t <= total + 1e-6; t += step) {
    const p = poseAt(S.keys, Math.min(t, total)); cam.position.set(...p.pos); cam.lookAt(...p.look);
    times.push(t); pos.push(cam.position.x, cam.position.y, cam.position.z); quat.push(cam.quaternion.x, cam.quaternion.y, cam.quaternion.z, cam.quaternion.w);
  }
  const p0 = poseAt(S.keys, 0); cam.position.set(...p0.pos); cam.lookAt(...p0.look);
  cam.fov = (2 * Math.atan(18 / p0.lens / (S.W / S.H)) * 180) / Math.PI; cam.updateProjectionMatrix();
  return { cam, clip: new THREE.AnimationClip('camera_flythrough', total, [
    new THREE.VectorKeyframeTrack('Camera.position', times, pos), new THREE.QuaternionKeyframeTrack('Camera.quaternion', times, quat)]) };
}

function mtlFor(S) {
  return S.layers.map((l) => { const p = resolvePreset(l.spec), c = new THREE.Color().setRGB(...p.color, THREE.LinearSRGBColorSpace).convertLinearToSRGB();
    return `newmtl ${l.id}\nKd ${c.r.toFixed(4)} ${c.g.toFixed(4)} ${c.b.toFixed(4)}\nKs ${(p.metal ? 0.8 : 0.25).toFixed(2)} ${(p.metal ? 0.8 : 0.25).toFixed(2)} ${(p.metal ? 0.8 : 0.25).toFixed(2)}\nNs ${Math.round((1 - (p.rough ?? 0.5)) ** 2 * 500)}\nd 1.0\nillum 2\n`; }).join('\n');
}

export async function exportAll(S, reel, formats = ['glb', 'gltf', 'obj', 'stl']) {
  const shared = {}, out = { files: {}, stats: {} };
  const { root, tris, verts } = exportGroup(S, reel, shared);
  const { cam, clip } = cameraClip(S);
  root.add(cam);
  out.stats = { layers: S.layers.length, triangles: Math.round(tris), vertices: verts, camera_clip_s: +clip.duration.toFixed(2) };
  const ex = new GLTFExporter(), opt = { onlyVisible: false, animations: [clip], includeCustomExtensions: false, maxTextureSize: 1024 };
  if (formats.includes('glb')) out.files['model.glb'] = { b64: b64(await ex.parseAsync(root, { ...opt, binary: true })) };
  if (formats.includes('gltf')) out.files['model.gltf'] = { text: JSON.stringify(await ex.parseAsync(root, { ...opt, binary: false })) };
  if (formats.includes('obj')) {
    root.remove(cam);
    out.files['model.obj'] = { text: 'mtllib model.mtl\n' + new OBJExporter().parse(root) };
    out.files['model.mtl'] = { text: mtlFor(S) };
  }
  if (formats.includes('stl')) {
    root.rotation.x = 0; root.remove(cam); root.updateMatrixWorld(true);   // STL keeps Z-up (3D-print convention)
    out.files['model.stl'] = { b64: b64(new STLExporter().parse(root, { binary: true }).buffer) };
  }
  if (shared.nm) out.files['textures/normal_noise.png'] = { b64: shared.nm.canvas.toDataURL('image/png').split(',')[1] };
  return out;
}

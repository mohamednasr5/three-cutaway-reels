import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';

const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
const rad = (d) => (d * Math.PI) / 180;
// Blender "XYZ" euler (R = Rz*Ry*Rx) == three.js order 'ZYX'
const euler = (deg = [0, 0, 0]) => new THREE.Euler(rad(deg[0]), rad(deg[1]), rad(deg[2]), 'ZYX');
const Z = new THREE.Vector3(0, 0, 1);

function uvSphere(r, wSeg = 48, hSeg = 24) {
  const g = new THREE.SphereGeometry(r, wSeg, hSeg);
  g.rotateX(Math.PI / 2); // poles along +Z like a Blender UV sphere
  return g;
}

// Catmull-Rom on a scalar list, uniform parameter
function radiusAt(radii, f) {
  const n = radii.length;
  if (n === 1) return radii[0];
  const i = Math.min(n - 2, Math.max(0, Math.floor(f)));
  const t = f - i;
  const p0 = radii[Math.max(0, i - 1)], p1 = radii[i], p2 = radii[i + 1], p3 = radii[Math.min(n - 1, i + 2)];
  const t2 = t * t, t3 = t2 * t;
  const r = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
  return Math.max(1e-4, r);
}

/** Variable-radius tube along a smooth curve, with flat or round caps. Indexed, with UVs. */
export function tubeGeometry(points, radii, { radial = 28, perSpan = 14, roundEnds = true } = {}) {
  const curve = new THREE.CatmullRomCurve3(points.map(V), false, 'centripetal');
  const N = Math.max(8, (points.length - 1) * perSpan);
  const fr = curve.computeFrenetFrames(N, false);
  const pos = [], nor = [], uv = [], idx = [];
  const ring = radial + 1;
  const centers = [], rs = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N, P = curve.getPoint(t), r = radiusAt(radii, t * (points.length - 1));
    centers.push(P); rs.push(r);
    for (let j = 0; j <= radial; j++) {
      const a = (j / radial) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
      const nx = fr.normals[i].x * c + fr.binormals[i].x * s, ny = fr.normals[i].y * c + fr.binormals[i].y * s, nz = fr.normals[i].z * c + fr.binormals[i].z * s;
      pos.push(P.x + r * nx, P.y + r * ny, P.z + r * nz); nor.push(nx, ny, nz); uv.push(t, j / radial);
    }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < radial; j++) {
    const a = i * ring + j, b = (i + 1) * ring + j;
    idx.push(a, a + 1, b, b, a + 1, b + 1);   // CCW seen from outside
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  const parts = [g];
  const addCap = (i, sign) => {
    const P = centers[i], r = rs[i], T = fr.tangents[i].clone().multiplyScalar(sign);
    if (roundEnds) {
      const s = uvSphere(r, 24, 12); s.translate(P.x, P.y, P.z); parts.push(s); return;
    }
    const c = new THREE.CircleGeometry(r, radial); // flat cap
    c.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(Z, T)); c.translate(P.x, P.y, P.z); parts.push(c);
  };
  addCap(0, -1); addCap(N, 1);
  return parts.length > 1 ? mergeGeometries(parts, false) : g;
}

const PROFILE = [1.25, 0.9, 0.74, 0.7, 0.74, 0.9, 1.2];

export const BUILDERS = {
  ellipsoid(p) {
    const m = new THREE.Mesh(uvSphere(1, 64, 32));
    m.position.set(...p.pos); m.scale.set(...p.size); m.rotation.copy(euler(p.rot));
    return m;
  },
  box(p) {
    const g = p.bevel ? new RoundedBoxGeometry(1, 1, 1, 3, p.bevel) : new THREE.BoxGeometry(1, 1, 1);
    const m = new THREE.Mesh(g); m.position.set(...p.pos); m.scale.set(...p.size); m.rotation.copy(euler(p.rot));
    return m;
  },
  cylinder(p) {
    const a = V(p.p0), b = V(p.p1), len = a.distanceTo(b);
    const g = new THREE.CylinderGeometry(p.r ?? 1, p.r ?? 1, len, 48);
    g.rotateX(Math.PI / 2); // axis -> Z
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(Z, b.clone().sub(a).normalize()));
    const mid = a.clone().add(b).multiplyScalar(0.5);
    g.translate(mid.x, mid.y, mid.z);
    return new THREE.Mesh(g);
  },
  torus(p) {
    const g = new THREE.TorusGeometry(p.major, p.minor, 16, 64);
    const ax = p.axis || 'z';
    if (ax === 'x') g.rotateY(Math.PI / 2); else if (ax === 'y') g.rotateX(Math.PI / 2);
    g.translate(...p.pos);
    return new THREE.Mesh(g);
  },
  tube(p) {
    const n = p.points.length, radii = p.radii || Array(n).fill(p.radius ?? 0.1);
    const g = tubeGeometry(p.points, radii, { roundEnds: p.round_ends !== false });
    if (p.scale) g.scale(...p.scale);
    return new THREE.Mesh(g);
  },
  bone(p) {
    const a = V(p.p0), b = V(p.p1), r = p.r;
    const pts = PROFILE.map((_, i) => a.clone().lerp(b, i / (PROFILE.length - 1)).toArray());
    const shaft = tubeGeometry(pts, PROFILE.map((k) => r * k), { roundEnds: false });
    const q = new THREE.Quaternion().setFromUnitVectors(Z, b.clone().sub(a).normalize());
    const parts = [shaft];
    for (const [pt, k] of [[a, 1.35], [b, 1.3]]) {
      const s = uvSphere(r * k, 32, 16); s.scale(1.0, 0.92, 0.75); s.applyQuaternion(q); s.translate(pt.x, pt.y, pt.z); parts.push(s);
    }
    return new THREE.Mesh(mergeGeometries(parts, false));
  },
};

/** async: imports glb/gltf/obj/stl (path relative to the project dir, served by the studio server). */
export async function importModel(p, baseUrl) {
  const url = new URL(p.path, baseUrl).href;
  const ext = p.path.split('.').pop().toLowerCase();
  let obj;
  if (ext === 'glb' || ext === 'gltf') obj = (await new GLTFLoader().loadAsync(url)).scene;
  else if (ext === 'obj') obj = await new OBJLoader().loadAsync(url);
  else if (ext === 'stl') obj = new THREE.Mesh(await new STLLoader().loadAsync(url));
  else throw new Error('unsupported import type .' + ext);
  const g = new THREE.Group(); g.add(obj);
  if (p.pos) g.position.set(...p.pos);
  const s = p.scale ?? 1; Array.isArray(s) ? g.scale.set(...s) : g.scale.setScalar(s);
  if (p.rot) g.rotation.copy(euler(p.rot));
  return g;
}

export async function buildLayerObject(layer, baseUrl) {
  if (layer.builder === 'import') return importModel(layer, baseUrl);
  const f = BUILDERS[layer.builder];
  if (!f) throw new Error(`unknown builder '${layer.builder}' in layer ${layer.id}`);
  return f(layer);
}

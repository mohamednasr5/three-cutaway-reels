import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RectAreaLightUniformsLib } from 'three/addons/lights/RectAreaLightUniformsLib.js';
import { makeLayerMaterials } from './materials.js';
import { buildLayerObject } from './geometry.js';

const smooth = (u) => u * u * (3 - 2 * u);
const lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

export function orbitPos(pos, look, deg) {
  const vx = pos[0] - look[0], vy = pos[1] - look[1], a = (deg * Math.PI) / 180;
  return [look[0] + vx * Math.cos(a) - vy * Math.sin(a), look[1] + vx * Math.sin(a) + vy * Math.cos(a), pos[2]];
}

/** camera keyframes in seconds, identical logic to the old Blender keyer but orbits follow a true arc */
export function cameraKeys(spec, tl) {
  const keys = [];
  const add = (t, pose, extra = {}) => {
    const last = keys[keys.length - 1];
    keys.push({ t: last ? Math.max(t, last.t) : t, pose, ...extra });
  };
  let cur = null;
  tl.segments.forEach((seg) => {
    const c = spec[seg.id];
    const start = seg.start, end = seg.end;
    if (c) {
      const pose = { pos: c.pos, look: c.look, lens: c.lens ?? 50, fstop: c.fstop ?? 4 };
      const move = c.move ?? 1.0;
      if (!cur) { add(0, pose); add(start, pose); } else { add(start - 0.15, cur); add(start - 0.15 + move, pose); }
      cur = pose;
      if (c.orbit) {
        const hold = start - 0.15 + move;
        add(hold, cur);
        const endPose = { ...cur, pos: orbitPos(cur.pos, cur.look, c.orbit) };
        add(end, endPose, { orbit: c.orbit, from: cur });
        cur = endPose;
      }
    }
  });
  add(tl.total, cur);
  return keys;
}

export function poseAt(keys, t) {
  if (t <= keys[0].t) return keys[0].pose;
  for (let i = 1; i < keys.length; i++) {
    const k0 = keys[i - 1], k1 = keys[i];
    if (t <= k1.t) {
      const d = k1.t - k0.t;
      if (d < 1e-6) return k1.pose;
      const u = (t - k0.t) / d;
      if (k1.orbit) {   // true arc around the look target, constant angular speed
        const from = k1.from;
        return { ...from, pos: orbitPos(from.pos, from.look, k1.orbit * u) };
      }
      const e = smooth(u);
      return { pos: lerp3(k0.pose.pos, k1.pose.pos, e), look: lerp3(k0.pose.look, k1.pose.look, e),
        lens: k0.pose.lens + (k1.pose.lens - k0.pose.lens) * e, fstop: k0.pose.fstop + (k1.pose.fstop - k0.pose.fstop) * e };
    }
  }
  return keys[keys.length - 1].pose;
}

function revealTrack(layer, tl) {
  const ids = tl.ids, vis = ids.map((sid) => (layer.show || []).some(([a, z]) => ids.indexOf(a) <= ids.indexOf(sid) && ids.indexOf(sid) <= ids.indexOf(z)) ? 1 : 0);
  const fade = layer.fade ?? 0.6, tr = [];
  let prev = vis[0];
  for (let i = 1; i < ids.length; i++) if (vis[i] !== prev) { const t0 = tl.segments[i].start - 0.05; tr.push({ t0, t1: t0 + fade, a: prev, b: vis[i] }); prev = vis[i]; }
  return { v0: vis[0], tr };
}
const revealAt = (rt, t) => { let v = rt.v0; for (const x of rt.tr) { if (t >= x.t1) v = x.b; else if (t > x.t0) v = x.a + (x.b - x.a) * smooth((t - x.t0) / (x.t1 - x.t0)); } return v; };

export function lensToVFov(lens, aspect) { return (2 * Math.atan(18 / lens / aspect) * 180) / Math.PI; }

/**
 * Builds the whole 3D scene from reel.json + timeline.json.
 * World is Z-up (same as the reel.json coordinates); exporters rotate to glTF Y-up.
 */
export async function buildScene(reel, tl, { baseUrl = location.href, shadows = true } = {}) {
  const sc = reel.scene, W = tl.w, H = tl.h;
  RectAreaLightUniformsLib.init();
  const scene = new THREE.Scene();
  scene.background = new THREE.Color().setRGB(...(sc.background || [0.012, 0.022, 0.034]), THREE.LinearSRGBColorSpace);
  const world = new THREE.Group(); world.name = 'world'; scene.add(world);

  const layers = [];
  for (const L of sc.layers) {
    const obj = await buildLayerObject(L, baseUrl);
    const mats = makeLayerMaterials(L);
    const noShadow = ['skin', 'dermis', 'glass', 'fur', 'feather'].includes(L.material) || L.cast_shadow === false;
    const meshes = [];
    obj.traverse((o) => { if (o.isMesh) { o.material = mats.opaque; o.castShadow = shadows && !noShadow; o.receiveShadow = shadows; meshes.push(o); } });
    obj.name = L.id; obj.userData.layer = L.id;
    world.add(obj);
    layers.push({ id: L.id, spec: L, obj, meshes, mats, track: revealTrack(L, tl), reveal: 1, forced: null });
  }

  // lights: soft rect-area lights (+ one shadow-casting key)
  const target = new THREE.Vector3(0, 0, (sc.radius || 15) * 0.6);
  (sc.lights || []).forEach((L, i) => {
    const d = new THREE.Vector3(...L.pos).length(), size = L.size || 8;
    const col = new THREE.Color().setRGB(...(L.color || [1, 1, 1]), THREE.LinearSRGBColorSpace);
    const ra = new THREE.RectAreaLight(col, (L.intensity ?? 1) * (d * d) / (size * size) * (sc.light_gain ?? 0.85), size, size);
    ra.position.set(...L.pos); ra.lookAt(target); ra.name = 'light' + i; world.add(ra);
    if (i === 0 && shadows) {
      const dl = new THREE.DirectionalLight(col, 1.2 * (L.intensity ?? 1)); dl.position.set(...L.pos); dl.target.position.copy(target);
      dl.castShadow = true; dl.shadow.mapSize.set(2048, 2048); dl.shadow.radius = 5; dl.shadow.bias = -0.0004; dl.shadow.normalBias = 0.01;
      const r = (sc.radius || 15) * 1.3, c = dl.shadow.camera; c.left = -r; c.right = r; c.top = r; c.bottom = -r; c.near = 1; c.far = d * 3;
      world.add(dl, dl.target);
    }
  });
  world.add(new THREE.HemisphereLight(0x9bb7d4, 0x2a1a14, sc.ambient ?? 0.2));

  const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 500);
  camera.up.set(0, 0, 1);
  const keys = cameraKeys(sc.camera, tl);

  function setTime(t, moveCamera = true) {
    const fps = tl.fps;
    for (const l of layers) {
      const r = revealAt(l.track, t), rr = l.forced ?? r;
      l.reveal = rr;
      const u = l.mats.uniforms; u.uReveal.value = rr; u.uPulsePhase.value = t * fps * (l.spec.pulse ? +(l.spec.pulse.speed ?? 0.05) : 0);
      const alpha = Math.min(1, Math.max(0, (l.spec.sweep ? 1 : rr) * (1 - (l.spec.ghost || 0)) + (l.spec.ghost || 0)));
      const full = !l.spec.sweep && rr >= 0.999;
      l.obj.visible = l.forced !== null ? l.forced > 0 : (alpha > 0.002 || (!!l.spec.sweep && rr > 0));
      const m = full ? l.mats.opaque : l.mats.blend;
      l.meshes.forEach((me) => { me.material = m; });
    }
    const p = poseAt(keys, t);
    if (!moveCamera) return p;
    camera.position.set(...p.pos); camera.up.set(0, 0, 1); camera.lookAt(...p.look);
    camera.fov = lensToVFov(p.lens, W / H); camera.updateProjectionMatrix();
    camera.userData.focus = new THREE.Vector3(...p.pos).distanceTo(new THREE.Vector3(...p.look));
    camera.userData.fstop = p.fstop;
    return p;
  }

  return { scene, world, camera, layers, keys, setTime, spec: sc, tl, W, H, target,
    attachEnvironment(renderer) {
      const pm = new THREE.PMREMGenerator(renderer);
      scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
      scene.environmentIntensity = sc.env_intensity ?? 0.25;
    } };
}

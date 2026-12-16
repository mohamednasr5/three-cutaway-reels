import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { buildScene } from './scene.js';
import { exportAll } from './exporters.js';

const $ = (id) => document.getElementById(id);
const REEL = window.__REEL__, TL = window.__TL__;
let S, renderer, controls, mode = 'free', playing = false, t0 = 0, tNow = 0;

async function main() {
  renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = REEL.scene.exposure ?? 1.0;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  S = await buildScene(REEL, TL, { baseUrl: location.href, shadows: true });
  S.attachEnvironment(renderer);
  S.layers.forEach((l) => { l.forced = 1; });
  const r = REEL.scene.radius || 15, tgt = S.target;
  S.camera.position.set(r * 1.2, -r * 1.7, tgt.z + r * 0.35); controls = new OrbitControls(S.camera, renderer.domElement);
  controls.target.copy(tgt); controls.enableDamping = true; S.camera.up.set(0, 0, 1); S.camera.fov = 35; S.camera.updateProjectionMatrix();
  controls.update();
  buildUI(); resize(); addEventListener('resize', resize); $('load').remove();
  renderer.setAnimationLoop(tick);
}

function buildUI() {
  const box = $('layers');
  S.layers.forEach((l) => {
    const row = document.createElement('label'); row.className = 'row';
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = true;
    cb.onchange = () => { l.forced = mode === 'free' ? (cb.checked ? 1 : 0) : null; l.userOn = cb.checked; };
    l.userOn = true; l.cb = cb;
    const sw = document.createElement('i'); const c = l.mats.preset.color; sw.style.background = `rgb(${c.map((x) => Math.round(255 * Math.pow(x, 1 / 2.2))).join(',')})`;
    row.append(cb, sw, document.createTextNode(l.id)); box.append(row);
  });
  $('ghostAll').onclick = () => { S.layers.forEach((l) => { l.cb.checked = true; l.userOn = true; l.forced = 1; }); };
  $('modeFree').onclick = () => setMode('free'); $('modeCine').onclick = () => setMode('cine');
  $('play').onclick = () => { playing = !playing; t0 = performance.now() - tNow * 1000; $('play').textContent = playing ? '⏸' : '▶'; };
  const sl = $('time'); sl.max = TL.total; sl.step = 1 / TL.fps; sl.oninput = () => { tNow = +sl.value; playing = false; $('play').textContent = '▶'; };
  const stepsBox = $('steps');
  TL.segments.forEach((s) => { const b = document.createElement('button'); b.textContent = s.kind === 'step' ? s.n : s.kind === 'hook' ? 'H' : '★'; b.title = s.label || s.id;
    b.onclick = () => { setMode('cine'); tNow = s.start + 0.8; sl.value = tNow; playing = false; $('play').textContent = '▶'; }; stepsBox.append(b); });
  [['glb', 'GLB'], ['gltf', 'glTF'], ['obj', 'OBJ'], ['stl', 'STL']].forEach(([f, n]) => { const b = document.createElement('button'); b.textContent = '⬇ ' + n;
    b.onclick = async () => { b.disabled = true; const old = b.textContent; b.textContent = '…';
      try { const res = await exportAll(S, REEL, [f]); for (const [name, v] of Object.entries(res.files)) {
        const blob = v.b64 ? new Blob([Uint8Array.from(atob(v.b64), (c) => c.charCodeAt(0))]) : new Blob([v.text]);
        const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name.split('/').pop(); a.click(); }
        $('stats').textContent = `${res.stats.layers} layers · ${res.stats.triangles.toLocaleString()} triangles`; }
      catch (e) { $('stats').textContent = 'export failed: ' + e.message; }
      b.disabled = false; b.textContent = old; };
    $('dl').append(b); });
  setMode('free');
}

function setMode(m) {
  mode = m; $('modeFree').classList.toggle('on', m === 'free'); $('modeCine').classList.toggle('on', m === 'cine');
  $('cine').style.display = m === 'cine' ? 'flex' : 'none'; controls.enabled = m === 'free';
  S.layers.forEach((l) => { l.forced = m === 'free' ? (l.userOn ? 1 : 0) : null; });
}

function resize() { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); S.camera.aspect = w / h; S.camera.updateProjectionMatrix(); }

let lastT = 0, slow = 0, lowered = 0;
function adapt(now) {   // keep software-GL / weak phones usable: drop pixel ratio, then shadows
  if (lastT) { const dt = now - lastT; slow = dt > 90 ? slow + 1 : Math.max(0, slow - 1); }
  lastT = now;
  if (slow > 6 && lowered < 2) { lowered++; slow = 0;
    if (lowered === 1) { renderer.setPixelRatio(Math.max(0.5, renderer.getPixelRatio() * 0.6)); resize(); }
    else { renderer.shadowMap.enabled = false; S.layers.forEach((l) => l.meshes.forEach((m) => { m.material.needsUpdate = true; })); } }
}
function tick(now) {
  adapt(now);
  if (mode === 'cine') {
    if (playing) { tNow = (now - t0) / 1000; if (tNow > TL.total) { tNow = 0; t0 = now; } $('time').value = tNow; }
    const p = S.setTime(tNow, true); S.camera.fov = 2 * Math.atan(18 / p.lens / S.camera.aspect) * 180 / Math.PI; S.camera.updateProjectionMatrix();
    const seg = TL.segments.find((s) => tNow >= s.start - 0.01 && tNow <= s.end + 0.3); $('cap').textContent = seg ? (seg.caps.find((c) => tNow >= c[0] && tNow <= c[1] + 0.05) || [0, 0, ''])[2] : '';
  } else { S.setTime(now / 1000, false); controls.update(); $('cap').textContent = ''; }
  renderer.render(S.scene, S.camera);
}
main().catch((e) => { $('load').textContent = 'Error: ' + e.message; console.error(e); });

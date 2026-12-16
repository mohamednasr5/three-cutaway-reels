import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { buildScene } from './scene.js';
import { exportAll } from './exporters.js';

const FINISH = {
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uGrain: { value: 0.018 }, uVig: { value: 0.35 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime,uGrain,uVig; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
    void main(){ vec4 c=texture2D(tDiffuse,vUv); vec2 d=vUv-0.5; float v=1.0-uVig*dot(d,d)*2.2;
      c.rgb*=v; c.rgb+= (h(vUv*1000.0+uTime)-0.5)*uGrain; gl_FragColor=c; }`,
};

window.studio = {
  async init(reel, tl, opts = {}) {
    const scale = opts.scale ?? 1, W = Math.round(tl.w * scale), H = Math.round(tl.h * scale);
    const canvas = document.getElementById('c');
    const r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(W, H, false);
    r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = reel.scene.exposure ?? 1.0;
    r.shadowMap.enabled = opts.shadows !== false; r.shadowMap.type = THREE.PCFSoftShadowMap;
    const S = await buildScene(reel, tl, { baseUrl: new URL('/project/', location.href).href, shadows: opts.shadows !== false });
    S.attachEnvironment(r);
    const target = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: opts.msaa ?? 4 });
    const comp = new EffectComposer(r, target);
    comp.setSize(W, H);
    comp.addPass(new RenderPass(S.scene, S.camera));
    let bokeh = null;
    if (opts.dof !== false) { bokeh = new BokehPass(S.scene, S.camera, { focus: 20, aperture: 0.0002, maxblur: 0.012 }); comp.addPass(bokeh); }
    comp.addPass(new OutputPass());
    const fin = new ShaderPass(FINISH); comp.addPass(fin);
    Object.assign(window.studio, { r, S, comp, bokeh, fin, W, H, tl, reel });
    return { W, H, layers: S.layers.map((l) => l.id), gl: r.getContext().getParameter(r.getContext().VERSION) };
  },
  frame(i) {
    const { S, comp, bokeh, fin, tl } = window.studio, t = i / tl.fps;
    const p = S.setTime(t);
    if (bokeh) { bokeh.uniforms.focus.value = S.camera.userData.focus; bokeh.uniforms.aperture.value = 0.0016 / (p.fstop * p.fstop) * (p.lens / 50); }
    fin.uniforms.uTime.value = (i % 97) * 0.37;
    comp.render();
    return t;
  },
  async export(formats) { const { S, reel } = window.studio; return exportAll(S, reel, formats); },
};
window.__ready = true;

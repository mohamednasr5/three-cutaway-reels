import * as THREE from 'three';

// color, rough, sss (weight), sss_r (tint), coat, spec, metal, trans, sheen, emit, bump=[freq, strength, dist], ridges
export const PRESETS = {
  skin: { color: [0.80, 0.54, 0.43], rough: 0.42, sss: 0.35, sss_r: [1.0, 0.35, 0.2], bump: [90, 0.35, 0.02], vary: 0.07 },
  dermis: { color: [0.78, 0.30, 0.27], rough: 0.5, sss: 0.5, sss_r: [1.0, 0.2, 0.1], bump: [40, 0.2, 0.02], vary: 0.08 },
  fingerprint: { color: [0.80, 0.54, 0.43], rough: 0.38, sss: 0.3, sss_r: [1.0, 0.35, 0.2], ridges: true, vary: 0.05 },
  fat: { color: [0.93, 0.78, 0.36], rough: 0.35, sss: 0.45, sss_r: [1.0, 0.7, 0.3], bump: [25, 0.15, 0.02], vary: 0.06 },
  nail: { color: [0.95, 0.72, 0.68], rough: 0.14, sss: 0.25, sss_r: [1.0, 0.5, 0.4], coat: 0.6, spec: 0.7 },
  nail_matrix: { color: [0.95, 0.93, 0.88], rough: 0.3, sss: 0.2, sss_r: [1.0, 0.8, 0.7] },
  bone: { color: [0.90, 0.85, 0.74], rough: 0.55, sss: 0.18, sss_r: [1.0, 0.8, 0.6], bump: [30, 0.4, 0.03], vary: 0.08 },
  cartilage: { color: [0.72, 0.88, 0.93], rough: 0.2, sss: 0.4, sss_r: [0.6, 0.9, 1.0], coat: 0.5, spec: 0.7 },
  tendon: { color: [0.93, 0.91, 0.86], rough: 0.26, sss: 0.15, sss_r: [1.0, 0.9, 0.8], coat: 0.5, bump: [120, 0.25, 0.01] },
  pulley: { color: [0.88, 0.80, 0.72], rough: 0.35, sss: 0.1, coat: 0.2 },
  nerve: { color: [0.96, 0.90, 0.55], rough: 0.35, sss: 0.1, emit: [[0.9, 0.8, 0.3], 0.15] },
  artery: { color: [0.62, 0.04, 0.04], rough: 0.22, coat: 0.6 },
  vein: { color: [0.10, 0.14, 0.42], rough: 0.28, coat: 0.5 },
  pacinian: { color: [0.95, 0.90, 0.70], rough: 0.2, sss: 0.3, sss_r: [1, 0.8, 0.5], coat: 0.4 },
  muscle: { color: [0.45, 0.07, 0.06], rough: 0.35, sss: 0.3, sss_r: [1.0, 0.2, 0.1], coat: 0.3, bump: [60, 0.3, 0.03], vary: 0.1 },
  organ: { color: [0.55, 0.12, 0.12], rough: 0.3, sss: 0.4, sss_r: [1.0, 0.2, 0.1], coat: 0.5, vary: 0.08 },
  fur: { color: [0.55, 0.40, 0.25], rough: 0.7, sheen: 0.4, bump: [200, 0.5, 0.02], vary: 0.12 },
  feather: { color: [0.35, 0.30, 0.25], rough: 0.5, sheen: 0.6, bump: [300, 0.4, 0.01], vary: 0.12 },
  eye: { color: [0.05, 0.03, 0.02], rough: 0.02, coat: 1.0, spec: 1.0 },
  metal: { color: [0.8, 0.8, 0.82], rough: 0.25, metal: 1.0 },
  steel: { color: [0.6, 0.62, 0.65], rough: 0.35, metal: 1.0 },
  car_paint: { color: [0.55, 0.02, 0.03], rough: 0.3, metal: 0.6, coat: 1.0 },
  glass: { color: [0.95, 0.98, 1.0], rough: 0.02, trans: 1.0, ior: 1.45 },
  concrete: { color: [0.55, 0.55, 0.53], rough: 0.9, bump: [8, 0.5, 0.05], vary: 0.1 },
  brick: { color: [0.55, 0.25, 0.18], rough: 0.85, bump: [12, 0.6, 0.05], vary: 0.14 },
  plaster: { color: [0.85, 0.82, 0.76], rough: 0.8, bump: [6, 0.2, 0.03], vary: 0.05 },
  rubber: { color: [0.03, 0.03, 0.03], rough: 0.7 },
  plastic: { color: [0.8, 0.8, 0.8], rough: 0.35, coat: 0.3 },
};

export function resolvePreset(layer) {
  const p = { ...(PRESETS[layer.material || 'plastic'] || PRESETS.plastic) };
  if (layer.color) p.color = layer.color;
  if (layer.rough !== undefined) p.rough = layer.rough;
  return p;
}

const NOISE = /* glsl */ `
float hash31(vec3 p){ p = fract(p*0.3183099+0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float vnoise(vec3 x){ vec3 i=floor(x); vec3 f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash31(i),hash31(i+vec3(1,0,0)),f.x),mix(hash31(i+vec3(0,1,0)),hash31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash31(i+vec3(0,0,1)),hash31(i+vec3(1,0,1)),f.x),mix(hash31(i+vec3(0,1,1)),hash31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0.5,s=0.0; for(int i=0;i<5;i++){ s+=a*vnoise(p); p=p*2.03+7.1; a*=0.5; } return s; }
vec3 perturbN(vec3 sp, vec3 sn, vec2 dH, float fd){
  vec3 sx = normalize(dFdx(sp)); vec3 sy = normalize(dFdy(sp));
  vec3 R1 = cross(sy, sn); vec3 R2 = cross(sn, sx);
  float det = dot(sx, R1) * fd;
  vec3 g = sign(det) * (dH.x*R1 + dH.y*R2);
  return normalize(abs(det)*sn - g);
}
`;

/** Build the two material variants (opaque / blended) of a layer, sharing one uniform set. */
export function makeLayerMaterials(layer) {
  const p = resolvePreset(layer);
  const sw = layer.sweep, pl = layer.pulse;
  const axisVec = (a) => new THREE.Vector3(a === 'x' ? 1 : 0, a === 'y' ? 1 : 0, a === 'z' ? 1 : 0);
  const u = {
    uReveal: { value: 1 }, uGhost: { value: +(layer.ghost || 0) },
    uSweepAxis: { value: axisVec(sw ? sw.axis || 'x' : 'x') }, uSweepDir: { value: sw ? +(sw.dir ?? 1) : 1 },
    uSweepMin: { value: sw ? +sw.min : 0 }, uSweepMax: { value: sw ? +sw.max : 1 }, uSweepSoft: { value: sw ? +(sw.soft ?? 1) : 1 },
    uPulseAxis: { value: axisVec(pl ? pl.axis || 'z' : 'z') }, uPulseFreq: { value: pl ? +(pl.freq ?? 0.5) : 0 },
    uPulsePhase: { value: 0 }, uPulseStr: { value: pl ? +(pl.strength ?? 6) : 0 },
    uPulseCol: { value: new THREE.Color(...(pl ? pl.color || [1, 1, 1] : [1, 1, 1])) },
    uBumpFreq: { value: p.bump ? p.bump[0] : 1 }, uBump: { value: p.bump ? p.bump[1] * p.bump[2] * 22 : 0 },
    uRidgeBump: { value: p.ridges ? 0.9 : 0 },
    uSssCol: { value: new THREE.Color(...(p.sss_r || [1, 0.4, 0.2])) }, uSss: { value: p.sss || 0 },
    uVar: { value: p.vary || 0 },
  };
  const defines = {};
  if (sw) defines.SWEEP = '';
  if (pl) defines.PULSE = '';
  if (p.bump) defines.BUMP = '';
  if (p.ridges) defines.RIDGES = '';
  if (p.sss) defines.SSS = '';
  if (p.vary) defines.VARY = '';

  const make = (transparent) => {
    const c = p.color;
    const m = new THREE.MeshPhysicalMaterial({ name: 'M_' + layer.id });
    m.color.setRGB(c[0], c[1], c[2], THREE.LinearSRGBColorSpace); // preset colours are linear, like the old Blender presets
    m.roughness = p.rough ?? 0.5;
    m.metalness = p.metal || 0;
    m.clearcoat = p.coat || 0; m.clearcoatRoughness = 0.12;
    m.specularIntensity = Math.min(1, (p.spec ?? 0.5) * 2);
    if (p.sheen) { m.sheen = p.sheen; m.sheenRoughness = 0.5; m.sheenColor = new THREE.Color().setRGB(c[0], c[1], c[2], THREE.LinearSRGBColorSpace).lerp(new THREE.Color(1, 1, 1), 0.4); }
    if (p.trans) { m.transmission = p.trans; m.ior = p.ior || 1.45; m.thickness = 0.3; }
    if (p.emit) { m.emissive.setRGB(...p.emit[0], THREE.LinearSRGBColorSpace); m.emissiveIntensity = p.emit[1]; }
    m.transparent = transparent;
    m.depthWrite = !transparent;
    m.defines = { ...defines };
    m.customProgramCacheKey = () => 'L_' + layer.id + (transparent ? 'b' : 'o');
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWPos; varying vec3 vOPos;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvOPos = position; vWPos = (modelMatrix * vec4(transformed,1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vWPos; varying vec3 vOPos;
uniform float uReveal,uGhost,uSweepDir,uSweepMin,uSweepMax,uSweepSoft,uPulseFreq,uPulsePhase,uPulseStr,uBumpFreq,uBump,uRidgeBump,uSss,uVar;
uniform vec3 uSweepAxis,uPulseAxis,uPulseCol,uSssCol;
${NOISE}
float layerAlpha(){
  float raw = uReveal;
  #ifdef SWEEP
    float c = dot(vWPos,uSweepAxis)*uSweepDir;
    float t = uReveal*((uSweepMax-uSweepMin)+uSweepSoft)+uSweepMin;
    raw = clamp((t-c)/uSweepSoft,0.0,1.0);
  #endif
  return clamp(raw*(1.0-uGhost)+uGhost,0.0,1.0);
}
float surfH(){
  float h = 0.0;
  #ifdef RIDGES
    vec2 q = vec2(vOPos.x*1.0, vOPos.z*1.4);
    float w = fbm(vOPos*2.2)*2.4 + fbm(vOPos*7.0)*0.5;
    h = 0.5+0.5*sin(length(q)*92.0 + w*5.0);
  #endif
  #ifdef BUMP
    h += fbm(vOPos*uBumpFreq);
  #endif
  return h;
}`)
        .replace('#include <alphamap_fragment>', '#include <alphamap_fragment>\nfloat lAlpha = layerAlpha();\ndiffuseColor.a *= lAlpha;\n#ifdef VARY\ndiffuseColor.rgb *= 1.0 + uVar*(fbm(vOPos*4.0)-0.5)*2.0;\n#endif')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
#if defined(BUMP) || defined(RIDGES)
  { float h = surfH(); float k = uBump + uRidgeBump; normal = perturbN(-vViewPosition, normal, vec2(dFdx(h),dFdy(h))*k, faceDirection); }
#endif`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
#ifdef PULSE
  { float s = dot(vWPos,uPulseAxis)*uPulseFreq - uPulsePhase; float fr = fract(s);
    totalEmissiveRadiance = uPulseCol * pow(1.0-fr,14.0) * uPulseStr * lAlpha; }
#endif`)
        .replace('#include <opaque_fragment>', `#ifdef SSS
  { float ndv = clamp(dot(normalize(normal), normalize(vViewPosition)),0.0,1.0);
    outgoingLight += diffuseColor.rgb * uSssCol * uSss * (0.10 + 0.55*pow(1.0-ndv,2.5)); }
#endif
#include <opaque_fragment>`);
    };
    return m;
  };
  return { opaque: make(false), blend: make(true), uniforms: u, preset: p };
}

// Deterministic film engine: every frame is the average of many jittered renders, so motion blur, lens blur and antialiasing are all physically sampled.
import * as THREE from './node_modules/three/build/three.module.js';
export { THREE };
export const W = 1920,
  H = 1080,
  FPS = 30,
  U = 1 / 100;
export const cl = (t, a = 0, b = 1) => Math.min(b, Math.max(a, t)),
  mix = (a, b, t) => a + (b - a) * t,
  mixv = (a, b, t) => a.map((v, i) => mix(v, b[i], t));
export const ramp = (t, a, b) => cl((t - a) / (b - a)),
  io = (t) => {
    t = cl(t);
    return t * t * t * (t * (6 * t - 15) + 10);
  },
  outE = (t) => {
    t = cl(t);
    return t >= 1 ? 1 : 1 - 2 ** (-10 * t);
  },
  outC = (t) => 1 - (1 - cl(t)) ** 3,
  inC = (t) => cl(t) ** 3;
export const spring = (t, f = 2.6, d = 7) => (t <= 0 ? 0 : 1 - Math.exp(-d * t) * Math.cos(2 * Math.PI * f * t));
export const rnd = (n) => {
  const x = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return x - Math.floor(x);
};
export const lin = (h) => new THREE.Color(h);
const cv = document.createElement('canvas');
cv.width = W;
cv.height = H;
document.body.append(cv);
export const R = new THREE.WebGLRenderer({
  canvas: cv,
  antialias: false,
  preserveDrawingBuffer: true,
  powerPreference: 'high-performance',
});
R.setPixelRatio(1);
R.setSize(W, H, false);
R.autoClear = false;
R.outputColorSpace = THREE.LinearSRGBColorSpace;
const rt = (o = {}) =>
  new THREE.WebGLRenderTarget(W, H, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    ...o,
  });
const one = rt({ depthBuffer: true }),
  acc = rt({ depthBuffer: false, type: THREE.FloatType }),
  b1 = new THREE.WebGLRenderTarget(W / 4, H / 4, { type: THREE.HalfFloatType }),
  b2 = b1.clone();
export const cam = new THREE.PerspectiveCamera(24, W / H, 0.05, 400);
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
quad.frustumCulled = false;
const qs = new THREE.Scene();
qs.add(quad);
const qc = new THREE.Camera();
const VS = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const pass = (fs, u, o = {}) =>
  new THREE.ShaderMaterial({
    vertexShader: VS,
    fragmentShader: 'varying vec2 v;' + fs,
    uniforms: u,
    depthTest: false,
    depthWrite: false,
    ...o,
  });
const mAdd = pass(
  'uniform sampler2D a;uniform float k;void main(){gl_FragColor=texture2D(a,v)*k;}',
  { a: { value: null }, k: { value: 1 } },
  { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation },
);
const mBlur = pass(
  'uniform sampler2D a;uniform vec2 d;uniform float th;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-10;i<=10;i++){float k=exp(-float(i*i)/38.);vec3 c=texture2D(a,v+d*float(i)).rgb;if(th>=0.)c=max(c-th,0.);s+=c*k;w+=k;}gl_FragColor=vec4(s/w,1.);}',
  { a: { value: null }, d: { value: new THREE.Vector2() }, th: { value: -1 } },
);
const mOut = pass(
  `uniform sampler2D a,b,o;uniform float bloom,vig,grain,seed,expo,fade;uniform vec3 fadeC;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 enc(vec3 c){return mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));}
void main(){vec3 c=texture2D(a,v).rgb*expo+texture2D(b,v).rgb*bloom;vec2 q=(v-.5)*vec2(1.78,1.);c*=1.-vig*smoothstep(.35,1.25,length(q));
vec4 t=texture2D(o,v);vec3 s=enc(clamp(c,0.,1.));s=s*(1.-t.a)+t.rgb;s=mix(s,fadeC,fade);
vec2 px=floor(v*vec2(1920.,1080.));float n=h(px+seed*vec2(37.,17.))+h(px+seed*vec2(11.,53.)+91.)-1.;s+=n*grain;gl_FragColor=vec4(s,1.);}`,
  {
    a: { value: acc.texture },
    b: { value: b1.texture },
    o: { value: null },
    bloom: { value: 0 },
    vig: { value: 0 },
    grain: { value: 0.012 },
    seed: { value: 0 },
    expo: { value: 1 },
    fade: { value: 0 },
    fadeC: { value: new THREE.Vector3() },
  },
);
// text layers
const layer = () => {
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d');
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  t.premultiplyAlpha = true;
  t.generateMipmaps = false;
  t.minFilter = THREE.LinearFilter;
  return { c, g, t };
};
export const front = layer(),
  back = layer();
// textures, loaded when a scene asks and dropped when it leaves
const cache = new Map();
const loader = new THREE.ImageLoader();
export async function tex(url, { srgb = true, mips = true } = {}) {
  if (cache.has(url)) return cache.get(url).t;
  const img = await loader.loadAsync(url);
  await img.decode?.();
  const t = new THREE.Texture(img);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.premultiplyAlpha = true;
  t.anisotropy = mips ? 16 : 1;
  t.generateMipmaps = mips;
  t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  cache.set(url, { t });
  return t;
}
export function drop(url) {
  const e = cache.get(url);
  if (e) {
    e.t.dispose();
    cache.delete(url);
  }
}
// a flat picture in space; premultiplied alpha, optional dimming, sheen and dither
export const UVS =
  'varying vec2 v;varying vec3 wp;void main(){v=uv;vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}';
export const picMat = (t, o = {}) => {
  const m = new THREE.ShaderMaterial({
    vertexShader: UVS,
    fragmentShader: `varying vec2 v;varying vec3 wp;uniform sampler2D map;uniform float op,gain,rad,satu;uniform vec2 size;uniform vec4 crop;uniform vec3 tint;uniform float tintA;
float rr(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
void main(){vec4 c=texture2D(map,crop.xy+v*crop.zw);float a=1.;if(rad>0.){float d=rr((v-.5)*size,size*.5,rad);a=1.-smoothstep(-.6*fwidth(d),.6*fwidth(d),d);}
c.rgb=mix(vec3(dot(c.rgb,vec3(.2126,.7152,.0722))),c.rgb,satu);c.rgb=mix(c.rgb,tint*c.a,tintA);gl_FragColor=vec4(c.rgb*gain,c.a)*a*op;}`,
    uniforms: {
      map: { value: t },
      op: { value: 1 },
      gain: { value: 1 },
      rad: { value: 0 },
      satu: { value: 1 },
      size: { value: new THREE.Vector2(1, 1) },
      crop: { value: new THREE.Vector4(0, 0, 1, 1) },
      tint: { value: new THREE.Color(1, 1, 1) },
      tintA: { value: 0 },
    },
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    ...o,
  });
  return m;
};
export const pic = (t, w, h, o = {}) => {
  const m = picMat(t);
  const g = new THREE.PlaneGeometry(w, h);
  const p = new THREE.Mesh(g, m);
  m.uniforms.size.value.set(w, h);
  if (o.rad) m.uniforms.rad.value = o.rad;
  p.renderOrder = o.z ?? 0;
  return p;
};
// analytic soft shadow of a rounded rectangle
export const shadow = (w, h, { blur = 0.6, op = 0.35, rad = 0.1, color = '#0a1330', z = 0 } = {}) => {
  const p = blur * 3;
  const m = new THREE.ShaderMaterial({
    vertexShader: UVS,
    fragmentShader: `varying vec2 v;uniform vec2 size,pad;uniform float blur,op,rad;uniform vec3 col;
vec4 erf4(vec4 x){vec4 s=sign(x),a=abs(x);x=1.+(.278393+(.230389+(.000972+.078108*a)*a)*a)*a;x*=x;return s-s/(x*x);}
void main(){vec2 p=(v-.5)*pad;vec4 e=vec4(p.x+size.x*.5,p.x-size.x*.5,p.y+size.y*.5,p.y-size.y*.5)/(blur*1.4142);e=erf4(e);float a=.25*(e.x-e.y)*(e.z-e.w);gl_FragColor=vec4(col*a*op,a*op);}`,
    uniforms: {
      size: { value: new THREE.Vector2(w, h) },
      pad: { value: new THREE.Vector2(w + p * 2, h + p * 2) },
      blur: { value: blur },
      op: { value: op },
      rad: { value: rad },
      col: { value: lin(color) },
    },
    transparent: true,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
  });
  const s = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m);
  s.scale.set(w + p * 2, h + p * 2, 1);
  s.renderOrder = z;
  s.setBlur = (b, o) => {
    const q = b * 3;
    m.uniforms.blur.value = b;
    m.uniforms.op.value = o;
    m.uniforms.pad.value.set(w + q * 2, h + q * 2);
    s.scale.set(w + q * 2, h + q * 2, 1);
  };
  return s;
};
// full-frame plate that ignores the camera
export const plate = (o = {}) => {
  const m = new THREE.ShaderMaterial({
    vertexShader: 'varying vec2 v;uniform vec4 pz;void main(){v=(uv-.5)/pz.z+.5+pz.xy;gl_Position=vec4(position.xy,.999,1.);}',
    fragmentShader:
      'varying vec2 v;uniform sampler2D map;uniform float op,gain;void main(){vec4 c=texture2D(map,v);gl_FragColor=vec4(c.rgb*gain,c.a)*op;}',
    uniforms: { map: { value: null }, op: { value: 1 }, gain: { value: 1 }, pz: { value: new THREE.Vector4(0, 0, 1, 0) } },
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
  });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m);
  p.frustumCulled = false;
  p.renderOrder = o.z ?? -100;
  return p;
};
export const backText = () => {
  const p = plate({ z: -90 });
  p.material.uniforms.map.value = back.t;
  p.material.fragmentShader =
    'varying vec2 v;uniform sampler2D map;uniform float op,gain;vec3 d(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}void main(){vec4 c=texture2D(map,v);vec3 k=c.a>0.?d(c.rgb/c.a):vec3(0.);gl_FragColor=vec4(k*c.a,c.a)*op;}';
  return p;
};
const hal = (i, b) => {
  let f = 1,
    r = 0;
  while (i > 0) {
    f /= b;
    r += f * (i % b);
    i = Math.floor(i / b);
  }
  return r;
};
export const setCam = ({ pos, at, up = [0, 1, 0], fov = 24, roll = 0, focus, ap = 0 }) => {
  cam.position.set(...pos);
  cam.up.set(...up);
  cam.fov = fov;
  cam.lookAt(...at);
  if (roll) cam.rotateZ(roll);
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  cam.userData = { focus: focus ?? Math.hypot(...pos.map((v, i) => v - at[i])), ap };
};
export const project = (x, y, z) => {
  const p = new THREE.Vector3(x, y, z).project(cam);
  return [((p.x + 1) * W) / 2, ((1 - p.y) * H) / 2];
};
export const sceneNew = () => new THREE.Scene();
const gc = R.getContext();
// draws one film frame. sc: {scene,bg,update(t),draw(g,t),drawBack(g,t),n,shutter,look}
export function shoot(sc, t, frame) {
  const N = sc.n?.(t) ?? 16,
    sh = (sc.shutter ?? 0.5) / FPS;
  R.setRenderTarget(acc);
  R.setClearColor(0, 0);
  R.clear();
  if (sc.drawBack) {
    back.g.clearRect(0, 0, W, H);
    sc.drawBack(back.g, t);
    back.t.needsUpdate = true;
  }
  const sp = N % 7 ? 7 : N % 5 ? 5 : 11; // must share no factor with N, or sub-frames repeat and blur turns into steps
  for (let i = 0; i < N; i++) {
    const ti = N === 1 ? 0 : (((i * sp) % N) + 0.5) / N - 0.5;
    sc.update(t + ti * sh);
    const jx = N === 1 ? 0 : (hal(i + 1, 2) - 0.5) * 1.15,
      jy = N === 1 ? 0 : (hal(i + 1, 3) - 0.5) * 1.15;
    const { focus, ap } = cam.userData;
    const r = Math.sqrt(hal(i + 1, 5)),
      a = hal(i + 1, 7) * 6.28318,
      ox = Math.cos(a) * r * ap,
      oy = Math.sin(a) * r * ap;
    const m = cam.projectionMatrix.elements;
    m[8] = (-m[0] * ox) / focus - (jx * 2) / W;
    m[9] = (-m[5] * oy) / focus - (jy * 2) / H;
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    cam.translateX(ox);
    cam.translateY(oy);
    cam.updateMatrixWorld();
    R.setRenderTarget(one);
    const bg = typeof sc.bg === 'function' ? sc.bg(t) : sc.bg;
    R.setClearColor(bg ?? '#000000', 1);
    R.clear();
    R.render(sc.scene, cam);
    R.setRenderTarget(acc);
    quad.material = mAdd;
    mAdd.uniforms.a.value = one.texture;
    mAdd.uniforms.k.value = 1 / N;
    R.render(qs, qc);
  }
  const L = typeof sc.look === 'function' ? sc.look(t) : (sc.look ?? {});
  if (L.bloom) {
    quad.material = mBlur;
    mBlur.uniforms.a.value = acc.texture;
    mBlur.uniforms.th.value = L.th ?? 0.7;
    mBlur.uniforms.d.value.set(((L.br ?? 1.6) / W) * 4, 0);
    R.setRenderTarget(b2);
    R.render(qs, qc);
    mBlur.uniforms.a.value = b2.texture;
    mBlur.uniforms.th.value = -1;
    mBlur.uniforms.d.value.set(0, ((L.br ?? 1.6) / H) * 4);
    R.setRenderTarget(b1);
    R.render(qs, qc);
  }
  front.g.clearRect(0, 0, W, H);
  sc.update(t);
  sc.draw?.(front.g, t);
  front.t.needsUpdate = true;
  const u = mOut.uniforms;
  u.o.value = front.t;
  u.bloom.value = L.bloom ?? 0;
  u.vig.value = L.vig ?? 0;
  u.grain.value = L.grain ?? 0.01;
  u.expo.value = L.expo ?? 1;
  u.seed.value = frame % 997;
  u.fade.value = L.fade ?? 0;
  u.fadeC.value.set(...(L.fadeC ?? [0, 0, 0]));
  quad.material = mOut;
  R.setRenderTarget(null);
  R.render(qs, qc);
  gc.finish();
}
// kinetic type
// one variable font from npm; swap in the product's own face here
export async function fonts() {
  for (const [f, u, w] of [
    ['ID', 'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2', '100 900'],
    ['JB', 'node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2', '100 800'],
  ]) {
    const x = new FontFace(f, `url(/${u})`, { weight: w });
    await x.load();
    document.fonts.add(x);
  }
}
export const setF = (g, size, fam = 'ID', ls = -0.04) => {
  const w = { ID: 600, JB: 500 }[fam];
  g.font = `${w} ${size}px ${fam}`;
  g.letterSpacing = ls * size + 'px';
  g.textBaseline = 'alphabetic';
  g.fontKerning = 'normal';
};
// words rise out of their own baseline; t in seconds from the entrance
export function rise(
  g,
  str,
  {
    x = W / 2,
    y,
    size = 140,
    fam = 'ID',
    ls = -0.045,
    color = '#fff',
    align = 'center',
    t,
    dur = 0.5,
    stag = 0.06,
    out = 1e9,
    lead = 1.02,
    od = 0.22,
  },
) {
  if (t <= 0 || t > out + od) return;
  setF(g, size, fam, ls);
  const lines = str.split('\n');
  let k = 0;
  const oe = inC(ramp(t, out, out + od));
  lines.forEach((ln, li) => {
    const words = ln.split(' ');
    const sp = g.measureText(' ').width + ls * size * 0;
    const ws = words.map((w) => g.measureText(w).width);
    const tot = ws.reduce((a, b) => a + b, 0) + sp * (words.length - 1);
    let cx = align === 'center' ? x - tot / 2 : align === 'right' ? x - tot : x;
    const by = y + li * size * lead;
    words.forEach((w, i) => {
      const e = outE(ramp(t, k * stag, k * stag + dur));
      k++;
      if (e > 0) {
        g.save();
        g.beginPath();
        g.rect(cx - size * 0.3, by - size * 0.98, ws[i] + size * 0.6, size * 1.28);
        g.clip();
        g.globalAlpha = cl(e * 3) * (1 - oe);
        g.fillStyle = typeof color === 'function' ? color(w, li, i) : color;
        g.textAlign = 'left';
        g.fillText(w, cx, by + (1 - e) * size * 1.08 - oe * size * 0.5);
        g.restore();
      }
      cx += ws[i] + sp;
    });
  });
}

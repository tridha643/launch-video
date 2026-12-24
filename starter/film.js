// The timeline. Replace both placeholder scenes; keep the shape: a scene is an async maker returning
// {scene, bg, update(t), draw(g,t), n?, look?, free?} with t in seconds from its own cut.
import { THREE, FPS, H, R, shoot, fonts, setCam, sceneNew, lin, mix, io, ramp, rise, pic, shadow } from './core.js';
const paper = () => {
  const c = document.createElement('canvas');
  c.width = 1280;
  c.height = 800;
  const g = c.getContext('2d');
  g.fillStyle = '#fff';
  g.fillRect(0, 0, 1280, 800);
  g.fillStyle = '#0f8a4e';
  g.fillRect(80, 560, 420, 130);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 16;
  return t;
};
const title = async () => ({
  scene: sceneNew(),
  bg: lin('#034ad5'),
  n: () => 1,
  update() {
    setCam({ pos: [0, 0, 20], at: [0, 0, 0] });
  },
  draw(g, t) {
    rise(g, 'Say it in four words.', { y: H / 2 + 50, t: t - 0.1 });
  },
});
const product = async () => {
  const scene = sceneNew(),
    s = shadow(8, 5),
    p = pic(paper(), 8, 5, { rad: 0.1, z: 1 });
  s.position.set(0.2, -0.5, -0.9);
  scene.add(s, p);
  return {
    scene,
    bg: lin('#e9ebf0'),
    n: () => 16,
    update(t) {
      const e = io(ramp(t, 0, 1.6));
      setCam({ pos: [mix(-5, 0, e), mix(3, 0, e), mix(18, 13, e)], at: [0, 0, 0], ap: 0.03 });
    },
  };
};
export const cut = [
  [0, title],
  [1.5, product],
  [4, null],
]; // seconds, on the beat grid and on whole frames
await fonts();
let cur = null,
  built = null;
window.renderAt = async (f) => {
  const t = f / FPS + 1e-6;
  const i = cut.findIndex((c, k) => cut[k + 1] && t >= c[0] && t < cut[k + 1][0]);
  if (i < 0) throw Error('frame past the end: ' + f);
  if (cur !== i) {
    built?.free?.();
    built = await cut[i][1](R);
    cur = i;
  }
  shoot(built, t - cut[i][0], f);
};
window.ready = true;

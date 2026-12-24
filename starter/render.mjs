// node render.mjs --from 0 --to 120 --out out/film [--workers 3] [--step 1] [--list 1,2,3] [--page index] [--resume]
import { chromium } from 'playwright';
import http from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { extname, sep } from 'node:path';
import { parseArgs } from 'node:util';

const ROOT = import.meta.dirname;
const TYPES = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ttf': 'font/ttf',
  '.woff2': 'font/woff2',
};

const { values: args } = parseArgs({
  options: {
    from: { type: 'string', default: '0' },
    to: { type: 'string' },
    step: { type: 'string', default: '1' },
    list: { type: 'string' },
    out: { type: 'string', default: 'out/film' },
    page: { type: 'string', default: 'index' },
    workers: { type: 'string', default: '2' },
    resume: { type: 'boolean', default: false },
  },
});
if (!args.list && !args.to) throw new Error('Pass --to <frame> or --list <frames>');

const framePath = (frame) => `${args.out}/${String(frame).padStart(5, '0')}.png`;

function framesToRender() {
  const frames = [];
  if (args.list) frames.push(...args.list.split(',').map(Number));
  else for (let f = Number(args.from); f < Number(args.to); f += Number(args.step)) frames.push(f);
  return args.resume ? frames.filter((f) => !existsSync(framePath(f))) : frames;
}

async function serveProject() {
  const server = http.createServer((req, res) => {
    const file = ROOT + decodeURIComponent(req.url.split('?')[0]);
    if (!file.startsWith(ROOT + sep) || file.includes('..') || !existsSync(file) || statSync(file).isDirectory()) {
      res.writeHead(404).end();
      return;
    }
    res.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' });
    createReadStream(file).pipe(res);
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  return server;
}

async function captureFrame(frame) {
  await window.renderAt(frame);
  const canvas = document.querySelector('canvas');
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let binary = '';
  for (let i = 0; i < bytes.length; i += 32768) binary += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(binary);
}

async function renderChunk(frames, port, onFrame) {
  const browser = await chromium.launch({
    args: [
      '--use-angle=swiftshader',
      '--use-gl=angle',
      '--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist',
      '--disable-gpu-watchdog',
      '--js-flags=--max-old-space-size=4096',
    ],
  });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.setDefaultTimeout(600000);
  page.on('console', (m) => {
    if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text()))
      console.log(`[${m.type()}]`, m.text().slice(0, 700));
  });
  page.on('pageerror', (e) => console.log('PAGE', e.stack?.slice(0, 700)));
  await page.goto(`http://127.0.0.1:${port}/${args.page}.html`);
  await page.waitForFunction('window.ready', null, { timeout: 120000 });
  for (const frame of frames) {
    writeFileSync(framePath(frame), Buffer.from(await page.evaluate(captureFrame, frame), 'base64'));
    onFrame();
  }
  await browser.close();
}

const frames = framesToRender();
mkdirSync(args.out, { recursive: true });
const server = await serveProject();
const started = Date.now();
const seconds = () => (Date.now() - started) / 1000;
let done = 0;
// neighbouring frames stay on one worker, so each loads as few scenes as possible
const size = Math.ceil(frames.length / Number(args.workers)) || 1;
const chunks = [];
for (let i = 0; i < frames.length; i += size) chunks.push(frames.slice(i, i + size));
await Promise.all(
  chunks.map((chunk) =>
    renderChunk(chunk, server.address().port, () => {
      done++;
      if (done % 20 === 0) console.log(`${done}/${frames.length}`, `${(seconds() / done).toFixed(2)}s/frame`);
    }),
  ),
);
server.close();
console.log('done', frames.length, `${seconds().toFixed(0)}s`);

// Renders GLB scenes to PNG with three.js in headless Chromium (software WebGL).
// Usage: node render.js <jobs.json> <three-root>
//   three-root: a directory holding node_modules/three (kept outside the repository)
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const jobsFile = process.argv[2], threeRoot = process.argv[3];
const jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
const page_html = `<!doctype html><html><body style="margin:0;background:#fff"><canvas id="c"></canvas>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
const canvas = document.getElementById('c');
let renderer = null, pmrem = null, envTex = null;
function v3(p) { return new THREE.Vector3(p[0], p[2], -p[1]); }   // model z-up to three y-up
window.renderJob = async (job) => {
  const W = job.width, H = job.height, SS = job.supersample || 1;
  if (!renderer) {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: false });
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    pmrem = new THREE.PMREMGenerator(renderer);
    envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  }
  renderer.toneMappingExposure = job.exposure || 1.0;
  renderer.setPixelRatio(1);
  renderer.setSize(W * SS, H * SS, false);
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(job.background || '#ECEAE5');
  scene.environment = envTex;
  scene.environmentIntensity = job.env || 0.55;
  const buf = await (await fetch('/file?p=' + encodeURIComponent(job.glb))).arrayBuffer();
  const gltf = await new GLTFLoader().parseAsync(buf, '');
  const root = new THREE.Group(); root.rotation.x = -Math.PI / 2; root.add(gltf.scene); scene.add(root);
  const cache = new Map();
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = true; o.receiveShadow = true;
    const src = o.material, key = src.name;
    if (!cache.has(key)) {
      const [cname, finish] = key.split('|');
      let m = src;
      if (finish === 'soft') {
        m = new THREE.MeshPhysicalMaterial({ color: src.color, roughness: 1.0, metalness: 0, sheen: cname === 'Oat' ? 0.9 : 0.25, sheenRoughness: 0.7, sheenColor: new THREE.Color(cname === 'Oat' ? 0xfff8ea : 0x444444) });
      } else if (finish === 'glass') {
        m = new THREE.MeshPhysicalMaterial({ color: src.color, roughness: 0.04, metalness: 0, transparent: true, opacity: job.domeOpacity || 0.62, clearcoat: 1.0, clearcoatRoughness: 0.03, envMapIntensity: 1.6, depthWrite: false });
      } else if (finish === 'gloss') {
        m = new THREE.MeshPhysicalMaterial({ color: src.color, roughness: 0.1, metalness: 0, clearcoat: 1.0 });
      } else if (finish === 'light') {
        m = new THREE.MeshStandardMaterial({ color: src.color, emissive: src.color, emissiveIntensity: cname === 'Teal' ? 0.55 : 0.9, roughness: 0.4 });
      } else if (finish === 'matte') {
        m = new THREE.MeshStandardMaterial({ color: src.color, roughness: 0.82, metalness: 0 });
      } else if (finish === 'satin') {
        m = new THREE.MeshStandardMaterial({ color: src.color, roughness: 0.5, metalness: 0 });
      } else if (finish === 'metal') {
        m = new THREE.MeshStandardMaterial({ color: src.color, roughness: 0.38, metalness: 0.9 });
      }
      m.side = THREE.DoubleSide;
      if (job.ghost && job.ghost.includes(cname + '|' + finish)) { m = m.clone(); m.transparent = true; m.opacity = job.ghostOpacity || 0.22; m.depthWrite = false; }
      cache.set(key, m);
    }
    o.material = cache.get(key);
    if (o.material.transparent) { o.castShadow = finishOf(key) !== 'glass' ? false : true; o.renderOrder = 2; }
  });
  function finishOf(k) { return k.split('|')[1]; }
  const cam = job.ortho
    ? new THREE.OrthographicCamera(-job.ortho * W / H, job.ortho * W / H, job.ortho, -job.ortho, 1, 20000)
    : new THREE.PerspectiveCamera(job.fov || 26, W / H, 5, 20000);
  cam.position.copy(v3(job.eye)); cam.up.set(0, 1, 0);
  if (job.up) cam.up.copy(v3(job.up));
  cam.lookAt(v3(job.target));
  cam.updateMatrixWorld();
  // lights placed relative to the camera so every view is lit the same way
  const tgt = v3(job.target);
  const fwd = new THREE.Vector3().subVectors(tgt, cam.position).normalize();
  const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0));
  if (right.lengthSq() < 1e-6) right.set(1, 0, 0);
  right.normalize();
  const R = job.radius || 300;
  const key = new THREE.DirectionalLight(0xfff3e2, job.keyIntensity || 2.6);
  const kd = new THREE.Vector3(0, 1, 0).multiplyScalar(1.15).addScaledVector(right, -0.75).addScaledVector(fwd, -0.55).normalize();
  key.position.copy(tgt).addScaledVector(kd, R * 5);
  key.target.position.copy(tgt);
  key.castShadow = true;
  key.shadow.mapSize.set(4096, 4096);
  const sc = key.shadow.camera; sc.left = -R * 1.6; sc.right = R * 1.6; sc.top = R * 1.6; sc.bottom = -R * 1.6; sc.near = R; sc.far = R * 9;
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.5; key.shadow.radius = 3;
  scene.add(key); scene.add(key.target);
  const fill = new THREE.DirectionalLight(0xdfe8ff, 0.7);
  fill.position.copy(tgt).addScaledVector(right, R * 4).addScaledVector(new THREE.Vector3(0, 1, 0), R * 1.5).addScaledVector(fwd, -R * 2);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffffff, 0.9);
  rim.position.copy(tgt).addScaledVector(fwd, R * 4).addScaledVector(new THREE.Vector3(0, 1, 0), R * 3).addScaledVector(right, R);
  scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xcfc8bd, 0.55));
  if (job.ground !== false) {
    const g = new THREE.Mesh(new THREE.PlaneGeometry(60000, 60000), new THREE.ShadowMaterial({ opacity: job.shadowOpacity !== undefined ? job.shadowOpacity : 0.3 }));
    g.rotation.x = -Math.PI / 2; g.position.y = (job.groundZ || 0) - 0.05; g.receiveShadow = true; scene.add(g);
  }
  renderer.render(scene, cam);
  let url;
  if (SS > 1) {
    const c2 = document.createElement('canvas'); c2.width = W; c2.height = H;
    const ctx = c2.getContext('2d'); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(canvas, 0, 0, W, H); url = c2.toDataURL('image/png');
  } else url = canvas.toDataURL('image/png');
  scene.traverse(o => { if (o.geometry) o.geometry.dispose(); });
  return url;
};
window.__ready = true;
</script></body></html>`;
const srv = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  let p;
  if (u.pathname === '/') { res.writeHead(200, { 'Content-Type': 'text/html' }); res.end(page_html); return; }
  if (u.pathname === '/file') p = u.searchParams.get('p');
  else if (u.pathname.startsWith('/three/')) p = path.join(threeRoot, 'node_modules', decodeURIComponent(u.pathname));
  else { res.writeHead(404); res.end(); return; }
  fs.readFile(p, (e, d) => {
    if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); res.end(d);
  });
}).listen(0, '127.0.0.1', async () => {
  const port = srv.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  page.on('console', m => { if (m.type() === 'error') console.log('console error:', m.text()); });
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.goto(`http://127.0.0.1:${port}/`);
  await page.waitForFunction('window.__ready === true', null, { timeout: 60000 });
  for (const job of jobs) {
    const t = Date.now();
    try {
      const url = await page.evaluate(j => window.renderJob(j), job);
      fs.writeFileSync(job.out, Buffer.from(url.split(',')[1], 'base64'));
      console.log('rendered', path.basename(job.out), ((Date.now() - t) / 1000).toFixed(1) + ' s');
    } catch (e) { console.log('FAILED', job.out, e.message.split('\n')[0]); }
  }
  await browser.close(); srv.close();
});

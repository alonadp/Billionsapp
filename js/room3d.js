// 3D-комната (Three.js): неоновый low-poly, свечение (bloom), камера с границами,
// тапы, режим «Расстановка». Публичный интерфейс совпадает с прежним Room.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { CONFIG } from './config.js';
import { SPRITES, UNIT_H } from './sprites.js';

const N = CONFIG.room.size, WALL_H = 3.8, WALL_T = 0.4;
const S2 = Math.SQRT2, SIN_E = 0.5774; // sin угла изометрии
const FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif';
const hdr = (hex, k = 1) => new THREE.Color(hex).multiplyScalar(k);

// ---------- процедурные текстуры ----------
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...repeat); }
  return t;
}
const floorTex = () => canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = '#1a1530'; g.fillRect(0, 0, w, h);
  g.fillStyle = '#211b3c'; g.fillRect(0, 0, w / 2, h / 2); g.fillRect(w / 2, h / 2, w / 2, h / 2);
  g.strokeStyle = 'rgba(170,130,255,.35)'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, h - 2);
}, [N, N]);
const wallTex = () => canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = '#26233f'; g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 3; g.strokeRect(0, 0, w, h);
  g.strokeStyle = 'rgba(160,130,255,.07)'; g.lineWidth = 1; g.strokeRect(6, 6, w - 12, h - 12);
}, [N, 4]);

function cityTex() {
  return canvasTex(1024, 640, (g, w, h) => {
    const sky = g.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, '#0a0620'); sky.addColorStop(0.55, '#2a0f55'); sky.addColorStop(1, '#6a1f8a');
    g.fillStyle = sky; g.fillRect(0, 0, w, h);
    let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const neon = ['#ff5fd2', '#5ef2e0', '#b48cff', '#ffb45e'];
    [[0.55, '#1a0f3a', 70], [0.7, '#10082a', 90], [0.85, '#07041a', 120]].forEach(([top, col, bw], layer) => {
      let x = -20;
      while (x < w) {
        const bwid = bw * (0.5 + rnd() * 0.9), bh = h * (1 - top) * (0.35 + rnd() * 0.75) + h * (top - 0.4) * rnd();
        g.fillStyle = col; g.fillRect(x, h - bh, bwid, bh);
        for (let wy = h - bh + 10; wy < h - 6; wy += 14) for (let wx = x + 6; wx < x + bwid - 6; wx += 12) {
          if (rnd() < 0.28) { g.fillStyle = neon[(rnd() * 4) | 0]; g.globalAlpha = 0.35 + rnd() * 0.6; g.fillRect(wx, wy, 5, 7); g.globalAlpha = 1; }
        }
        if (layer > 0 && rnd() < 0.4) { // неоновая вывеска
          g.fillStyle = neon[(rnd() * 4) | 0]; g.shadowColor = g.fillStyle; g.shadowBlur = 18;
          g.fillRect(x + bwid - 10, h - bh + 30, 5, 60 + rnd() * 60); g.shadowBlur = 0;
        }
        x += bwid + 2;
      }
    });
    const haze = g.createLinearGradient(0, h * 0.6, 0, h);
    haze.addColorStop(0, 'rgba(180,80,255,0)'); haze.addColorStop(1, 'rgba(200,90,255,.35)');
    g.fillStyle = haze; g.fillRect(0, h * 0.6, w, h * 0.4);
  });
}
function rainTex() {
  const t = canvasTex(256, 512, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(190,170,255,.55)'; g.lineWidth = 1.2;
    let s = 3; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 70; i++) { const x = r() * w, y = r() * h, l = 18 + r() * 40; g.globalAlpha = 0.25 + r() * 0.6; g.beginPath(); g.moveTo(x, y); g.lineTo(x - l * 0.12, y + l); g.stroke(); }
  }, [1, 1]);
  return t;
}
function neonTex(lines, color, w = 512, h = 256) {
  return canvasTex(w, h, (g, W, H) => {
    g.clearRect(0, 0, W, H);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    const fs = Math.min(H / lines.length * 0.7, W / 6);
    g.font = `700 ${fs}px ${FONT}`;
    lines.forEach((s, i) => {
      const y = H / 2 + (i - (lines.length - 1) / 2) * fs * 1.15;
      g.shadowColor = color; g.shadowBlur = 24; g.fillStyle = color; g.fillText(s, W / 2, y);
      g.shadowBlur = 0; g.fillStyle = '#fff'; g.globalAlpha = 0.85; g.fillText(s, W / 2, y); g.globalAlpha = 1;
    });
  });
}
function holoTex() {
  return canvasTex(512, 256, (g, w, h) => {
    g.fillStyle = 'rgba(10,40,60,.55)'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#5ef2e0'; g.lineWidth = 2; g.strokeRect(4, 4, w - 8, h - 8);
    g.shadowColor = '#5ef2e0'; g.shadowBlur = 8;
    g.beginPath(); g.arc(w * 0.28, h * 0.5, h * 0.32, 0, 7); g.stroke();
    g.beginPath(); g.arc(w * 0.28, h * 0.5, h * 0.2, 0, 7); g.stroke();
    g.beginPath(); g.moveTo(w * 0.28, h * 0.5); g.lineTo(w * 0.28 + h * 0.3, h * 0.3); g.stroke();
    g.beginPath(); g.moveTo(w * 0.55, h * 0.75);
    [0.62, 0.7, 0.78, 0.86, 0.94].forEach((x, i) => g.lineTo(w * x, h * (0.7 - ((i * 37) % 5) * 0.08)));
    g.stroke();
    for (let i = 0; i < 4; i++) g.strokeRect(w * 0.55, h * (0.15 + i * 0.1), w * (0.2 + (i % 3) * 0.1), 8);
  });
}

// ---------- сборка 3D-предмета из боксов ----------
function buildItem(id, anim) {
  const it = CONFIG.items[id], root = new THREE.Group();
  const W = it.size.w, D = it.size.d, cx = W / 2, cz = D / 2;
  const hl = [];
  for (const p of SPRITES[id]) {
    const w = p.w, d = p.d, h = p.h * UNIT_H, y0 = p.z * UNIT_H;
    const geo = new THREE.BoxGeometry(w, h, d);
    let mats;
    if (p.neon) {
      const m = new THREE.MeshBasicMaterial({ color: hdr(p.c, 1.9) }); mats = m;
    } else {
      const base = new THREE.MeshStandardMaterial({ color: p.c, roughness: 0.6, metalness: 0.15 });
      const face = k => {
        const v = p.faces && p.faces[k]; if (!v) return base;
        const m = new THREE.MeshStandardMaterial({ color: '#08080c', roughness: 0.4, emissive: new THREE.Color(typeof v === 'function' ? v(0) : v), emissiveIntensity: 1.6 });
        if (typeof v === 'function') anim.push({ m, f: v });
        return m;
      };
      // порядок граней BoxGeometry: +x, -x, +y, -y, +z, -z ; right=+x, left=+z
      mats = [face('right'), base, base, base, face('left'), base];
    }
    const mesh = new THREE.Mesh(geo, mats);
    mesh.position.set(p.x + w / 2 - cx, y0 + h / 2, p.y + d / 2 - cz);
    mesh.castShadow = !p.neon; mesh.receiveShadow = true;
    mesh.userData.id = id;
    root.add(mesh);
  }
  // невидимый «хитбокс» на весь footprint — тап попадает и между ножками стола
  const hh = it.height / 69, hit = new THREE.Mesh(new THREE.BoxGeometry(W, hh, D), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.y = hh / 2; hit.userData.id = id; root.add(hit);
  root.userData.id = id;
  return root;
}

export class Room {
  /** hooks: { onTap(id), bubble(id)->{l1,l2,hot}, onLayout(), onSelect(id), onBlocked() } */
  constructor(canvas, state, hooks) {
    this.canvas = canvas; this.state = state; this.hooks = hooks;
    this.mode = 'play'; this.selected = null; this.active = true;
    this.ptr = null; this.dragPos = null; this.anim = []; this.items = {}; this.bubbles = {};
    this.t0 = performance.now(); this.last = this.t0;

    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    const scene = this.scene = new THREE.Scene();
    scene.background = new THREE.Color('#06050c');
    scene.fog = new THREE.Fog('#06050c', 38, 70);

    this.cam3 = new THREE.OrthographicCamera(-10, 10, 10, -10, 0.1, 200);
    this.target = new THREE.Vector3(N / 2, 1.4, N / 2);
    this.buildLights(); this.buildShell();
    for (const id of Object.keys(CONFIG.items)) {
      const g = buildItem(id, this.anim); this.items[id] = g; scene.add(g);
      const b = document.createElement('div'); b.className = 'bubble';
      b.innerHTML = '<i></i><b></b><span></span>'; canvas.parentElement.append(b); this.bubbles[id] = { el: b, key: '' };
    }
    this.hl = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.4, depthWrite: false }));
    this.hl.rotation.x = -Math.PI / 2; this.hl.position.y = 0.02; this.hl.visible = false; scene.add(this.hl);

    this.composer = new EffectComposer(r);
    this.composer.addPass(new RenderPass(scene, this.cam3));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.85, 0.65, 0.62);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    this.ray = new THREE.Raycaster(); this.ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this.resize(); this.syncItems();
    this.clampCam(); this.updateCam();
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement);
    this.bind();
    r.setAnimationLoop(() => this.frame());
  }

  // ---------- сцена ----------
  buildLights() {
    const s = this.scene;
    s.add(new THREE.HemisphereLight('#9a8cff', '#2a1f4a', 1.5));
    const key = new THREE.DirectionalLight('#d6c8ff', 1.9);
    key.position.set(10, 16, 6); key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 4; key.shadow.bias = -0.0005;
    const sc = key.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 9; sc.bottom = -9; sc.near = 1; sc.far = 40;
    key.target.position.set(N / 2, 0, N / 2); s.add(key, key.target);
    const pl = (c, i, x, y, z, d) => { const l = new THREE.PointLight(c, i, d, 1.6); l.position.set(x, y, z); s.add(l); return l; };
    this.winLight = pl('#9a5cff', 30, 1.4, 2.6, 2.6, 12);
    pl('#5ef2e0', 5, 1.6, 2.6, 1.0, 7);
    pl('#ff5fd2', 5, 4.2, 2.8, 6.2, 8);
  }

  buildShell() {
    const s = this.scene;
    const floor = new THREE.Mesh(new THREE.BoxGeometry(N, 0.5, N), new THREE.MeshStandardMaterial({ map: floorTex(), roughness: 0.3, metalness: 0.4 }));
    floor.position.set(N / 2, -0.25, N / 2); floor.receiveShadow = true; s.add(floor);
    const wallMat = new THREE.MeshStandardMaterial({ map: wallTex(), roughness: 0.85, metalness: 0.1 });
    const wl = new THREE.Mesh(new THREE.BoxGeometry(WALL_T, WALL_H, N + WALL_T), wallMat);
    wl.position.set(-WALL_T / 2, WALL_H / 2, N / 2 - WALL_T / 2); wl.receiveShadow = true; s.add(wl);
    const wr = new THREE.Mesh(new THREE.BoxGeometry(N, WALL_H, WALL_T), wallMat);
    wr.position.set(N / 2, WALL_H / 2, -WALL_T / 2); wr.receiveShadow = true; s.add(wr);

    // неоновые линии: периметр пола, плинтус, верхняя кромка стен
    const neon = (w, h, d, x, y, z, c = '#b48cff', k = 1.8) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: hdr(c, k) })); m.position.set(x, y, z); s.add(m); return m;
    };
    neon(N + 0.1, 0.07, 0.07, N / 2, 0.04, N + 0.05);
    neon(0.07, 0.07, N + 0.1, N + 0.05, 0.04, N / 2);
    neon(0.07, 0.05, N, 0.04, 0.12, N / 2, '#b48cff', 1.3);
    neon(N, 0.05, 0.07, N / 2, 0.12, 0.04, '#b48cff', 1.3);
    neon(0.08, 0.08, N + 0.4, -WALL_T / 2, WALL_H, N / 2 - WALL_T / 2, '#8a6bff', 1.2);
    neon(N + 0.4, 0.08, 0.08, N / 2 - WALL_T / 2, WALL_H, -WALL_T / 2, '#8a6bff', 1.2);

    // окно с городом (левая стена, плоскость x=0)
    const win = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 2.6), new THREE.MeshBasicMaterial({ map: cityTex(), toneMapped: false }));
    win.rotation.y = Math.PI / 2; win.position.set(0.01, 2.0, 2.6); s.add(win);
    this.rain = rainTex();
    const rainM = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 2.6), new THREE.MeshBasicMaterial({ map: this.rain, transparent: true, depthWrite: false }));
    rainM.rotation.y = Math.PI / 2; rainM.position.set(0.02, 2.0, 2.6); s.add(rainM);
    const fr = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color: '#0d0c18', roughness: 0.5, metalness: 0.6 })); m.position.set(x, y, z); s.add(m); };
    fr(0.12, 0.12, 4.4, 0.06, 3.36, 2.6); fr(0.12, 0.12, 4.4, 0.06, 0.64, 2.6);
    fr(0.12, 2.7, 0.12, 0.06, 2.0, 0.4); fr(0.12, 2.7, 0.12, 0.06, 2.0, 4.8); fr(0.1, 2.6, 0.06, 0.06, 2.0, 2.6);

    // неоновые вывески и голо-панель
    const sign = (tex, w, h, x, y, z, ry) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false }));
      m.position.set(x, y, z); m.rotation.y = ry; s.add(m); return m;
    };
    sign(neonTex(['FROM $0', 'TO BILLIONS'], '#ff5fd2'), 2.4, 1.2, 0.03, 3.0, 6.0, Math.PI / 2);
    sign(neonTex(['CODE', '24/7'], '#5ef2e0'), 1.5, 1.1, 5.9, 2.9, 0.03, 0);
    sign(neonTex(['HUSTLE'], '#b48cff'), 2.0, 0.8, 4.6, 2.2, 0.03, 0);
    sign(neonTex(['₿'], '#ffb45e', 256, 256), 0.9, 0.9, 7.2, 2.8, 0.03, 0);
    sign(holoTex(), 2.4, 1.2, 1.6, 2.4, 0.03, 0);
  }

  // ---------- размеры / камера ----------
  resize() {
    const p = this.canvas.parentElement, w = p.clientWidth, h = p.clientHeight;
    this.vw = w; this.vh = h;
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.bloom.resolution.set(w / 2, h / 2);
    this.ppu = Math.max(40, Math.min(92, h / 12.5)); // пикселей на единицу мира
    this.clampCam(); this.updateCam();
  }
  // экранные оси цели: a вправо, b вглубь комнаты
  clampCam() {
    const t = this.target, a = (t.x - t.z) / S2, b = (t.x + t.z) / S2;
    const hwA = this.vw / 2 / this.ppu, hwB = this.vh / 2 / (this.ppu * SIN_E);
    const clampAxis = (v, lo, hi, half) => (hi - lo <= 2 * half ? (lo + hi) / 2 : Math.max(lo + half, Math.min(hi - half, v)));
    const a2 = clampAxis(a, -N / S2 - 0.8, N / S2 + 0.8, hwA);
    const b2 = clampAxis(b, -1.8, N * S2 + 0.8, hwB * 0.78);
    t.x = (a2 + b2) / S2; t.z = (b2 - a2) / S2;
  }
  updateCam() {
    const c = this.cam3, hw = this.vw / 2 / this.ppu, hh = this.vh / 2 / this.ppu;
    c.left = -hw; c.right = hw; c.top = hh; c.bottom = -hh; c.updateProjectionMatrix();
    c.position.set(this.target.x + 30, this.target.y + 30, this.target.z + 30);
    c.lookAt(this.target);
  }

  // ---------- модель / расстановка ----------
  rect(id, pos = this.state.layout[id]) {
    const s = CONFIG.items[id].size, odd = pos.rot % 2 === 1;
    return { x: pos.x, y: pos.y, w: odd ? s.d : s.w, d: odd ? s.w : s.d };
  }
  canPlace(id, pos) {
    const r = this.rect(id, pos);
    if (r.x < 0 || r.y < 0 || r.x + r.w > N || r.y + r.d > N) return false;
    for (const other of Object.keys(CONFIG.items)) {
      if (other === id) continue;
      const o = this.rect(other);
      if (r.x < o.x + o.w && o.x < r.x + r.w && r.y < o.y + o.d && o.y < r.y + r.d) return false;
    }
    return true;
  }
  place(id, pos, lift = 0) {
    const r = this.rect(id, pos), g = this.items[id];
    g.position.set(pos.x + r.w / 2, lift, pos.y + r.d / 2);
    g.rotation.y = (-pos.rot * Math.PI) / 2;
  }
  syncItems() { for (const id of Object.keys(CONFIG.items)) this.place(id, this.state.layout[id]); }
  setMode(m) { this.mode = m; this.selected = null; this.ptr = null; this.dragPos = null; this.syncItems(); }
  setActive(on) { this.active = on; this.last = performance.now(); }

  rotateSelected() {
    const id = this.selected; if (!id) return false;
    const pos = this.state.layout[id], old = this.rect(id, pos), rot = (pos.rot + 1) % 4;
    const nr = this.rect(id, { ...pos, rot });
    const bx = Math.round(old.x + old.w / 2 - nr.w / 2), by = Math.round(old.y + old.d / 2 - nr.d / 2);
    const tries = [];
    for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) tries.push([bx + dx, by + dy]);
    tries.sort((a, b) => Math.hypot(a[0] - bx, a[1] - by) - Math.hypot(b[0] - bx, b[1] - by));
    for (const [x, y] of tries) {
      const np = { x, y, rot };
      if (this.canPlace(id, np)) { this.state.layout[id] = np; this.place(id, np); this.hooks.onLayout(); return true; }
    }
    return false;
  }

  // ---------- ввод ----------
  rayFrom(px, py) {
    this.ray.setFromCamera(new THREE.Vector2((px / this.vw) * 2 - 1, -(py / this.vh) * 2 + 1), this.cam3);
    return this.ray;
  }
  groundAt(px, py) {
    const v = new THREE.Vector3();
    return this.rayFrom(px, py).ray.intersectPlane(this.ground, v) ? v : null;
  }
  hitTest(px, py) {
    const hits = this.rayFrom(px, py).intersectObjects(Object.values(this.items), true);
    return hits.length ? hits[0].object.userData.id || null : null;
  }
  /** Экранные координаты центра предмета (для тестов/отладки). */
  screenOf(id, h = 0.5) {
    const g = this.items[id], v = new THREE.Vector3(g.position.x, h, g.position.z).project(this.cam3);
    return [((v.x + 1) / 2) * this.vw, ((1 - v.y) / 2) * this.vh];
  }

  bind() {
    const c = this.canvas;
    c.addEventListener('pointerdown', e => {
      c.setPointerCapture(e.pointerId);
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top;
      const hit = this.hitTest(px, py);
      this.ptr = { id: e.pointerId, sx: px, sy: py, moved: false, hit, tStart: this.target.clone(), drag: null };
      if (this.mode === 'arrange' && hit) {
        this.selected = hit;
        const g = this.groundAt(px, py), p = this.state.layout[hit], r = this.rect(hit);
        this.ptr.drag = { id: hit, off: g ? [p.x + r.w / 2 - g.x, p.y + r.d / 2 - g.z] : [0, 0] };
        this.hooks.onSelect && this.hooks.onSelect(hit);
      }
    });
    c.addEventListener('pointermove', e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return;
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top;
      if (!p.moved && Math.hypot(px - p.sx, py - p.sy) > 6) p.moved = true;
      if (!p.moved) return;
      if (p.drag) {
        const g = this.groundAt(px, py); if (!g) return;
        const id = p.drag.id, rot = this.state.layout[id].rot, r = this.rect(id, { x: 0, y: 0, rot });
        const pos = { x: Math.round(g.x + p.drag.off[0] - r.w / 2), y: Math.round(g.z + p.drag.off[1] - r.d / 2), rot };
        this.dragPos = { id, pos, ok: this.canPlace(id, pos), fx: g.x + p.drag.off[0] - r.w / 2, fy: g.z + p.drag.off[1] - r.d / 2 };
      } else {
        // экранный сдвиг → сдвиг цели вдоль осей экрана
        const dx = (px - p.sx) / this.ppu, dy = (py - p.sy) / (this.ppu * SIN_E);
        const a0 = (p.tStart.x - p.tStart.z) / S2 - dx, b0 = (p.tStart.x + p.tStart.z) / S2 - dy;
        this.target.x = (a0 + b0) / S2; this.target.z = (b0 - a0) / S2;
        this.clampCam(); this.updateCam();
      }
    });
    const end = e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return;
      this.ptr = null;
      if (e.type === 'pointercancel') { this.dragPos = null; this.syncItems(); return; }
      if (p.drag && p.moved && this.dragPos) {
        const d = this.dragPos; this.dragPos = null;
        if (d.ok) { this.state.layout[d.id] = d.pos; this.hooks.onLayout(); } else this.hooks.onBlocked && this.hooks.onBlocked();
        this.syncItems();
      } else if (!p.moved) {
        if (this.mode === 'play' && p.hit) this.hooks.onTap(p.hit);
        else if (this.mode === 'arrange') { this.selected = p.hit || null; this.hooks.onSelect && this.hooks.onSelect(this.selected); }
      }
    };
    c.addEventListener('pointerup', end); c.addEventListener('pointercancel', end);
  }

  // ---------- кадр ----------
  frame() {
    if (!this.active || document.hidden) return;
    const now = performance.now(), dt = Math.min(0.1, (now - this.last) / 1000), t = (now - this.t0) / 1000; this.last = now;
    for (const a of this.anim) a.m.emissive.set(a.f(t));
    this.rain.offset.y -= dt * 0.9; this.rain.offset.x += dt * 0.08;
    this.winLight.intensity = 28 + Math.sin(t * 1.3) * 3;

    // перетаскивание
    if (this.dragPos) this.place(this.dragPos.id, { ...this.dragPos.pos }, 0.25);
    const hlId = this.mode === 'arrange' ? (this.dragPos ? this.dragPos.id : this.selected) : null;
    if (hlId) {
      const pos = this.dragPos ? this.dragPos.pos : this.state.layout[hlId], r = this.rect(hlId, pos);
      const ok = this.dragPos ? this.dragPos.ok : true;
      this.hl.visible = true; this.hl.scale.set(r.w + 0.3, r.d + 0.3, 1); this.hl.position.set(pos.x + r.w / 2, 0.03, pos.y + r.d / 2);
      this.hl.material.color.set(ok ? '#b48cff' : '#ff5a78');
    } else this.hl.visible = false;

    this.composer.render();
    this.updateBubbles();
  }

  updateBubbles() {
    for (const id of Object.keys(CONFIG.items)) {
      const b = this.bubbles[id], el = b.el;
      if (this.mode !== 'play') { el.style.opacity = 0; continue; }
      const data = this.hooks.bubble(id), key = data.l1 + '|' + data.l2 + '|' + data.hot;
      if (key !== b.key) {
        b.key = key; el.className = 'bubble' + (data.hot ? ' hot' : '');
        el.children[1].textContent = data.l1; el.children[2].textContent = data.l2;
      }
      const g = this.items[id], H = CONFIG.items[id].height / 69;
      const v = new THREE.Vector3(g.position.x, H + 0.55, g.position.z).project(this.cam3);
      el.style.opacity = 1;
      el.style.transform = `translate(${((v.x + 1) / 2) * this.vw}px, ${((1 - v.y) / 2) * this.vh}px) translate(-50%, -100%)`;
    }
  }
}

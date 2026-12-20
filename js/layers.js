// Слоёная комната: полнокадровые PNG-слои из assets/layers/manifest.json.
//  - тап по предмету определяется по альфа-каналу его слоя (клик по пикселю предмета);
//  - камера: свайп с границами; расстановка: перетаскивание по «полу» + зеркало (поворот ≈90° в изометрии);
//  - уровни предметов: layer.levels = { "4": "pc_l4.png", "8": "pc_l8.png" } — берётся максимальный ≤ уровня.
import { CONFIG } from './config.js';

const loadImg = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('нет файла ' + src)); i.src = src; });
const inPoly = (x, y, poly) => {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
};

export class LayerRoom {
  static async create(canvas, state, hooks, manifest, baseUrl) {
    const r = new LayerRoom(canvas, state, hooks, manifest, baseUrl);
    await r.load();
    r.start();
    return r;
  }

  constructor(canvas, state, hooks, man, base) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.state = state; this.hooks = hooks;
    this.man = man; this.base = base;
    this.CW = man.canvas.w; this.CH = man.canvas.h;
    this.mode = 'play'; this.selected = null; this.active = true;
    this.cam = { x: this.CW / 2, y: this.CH / 2 }; this.ptr = null; this.drag = null;
    this.imgs = {}; this.alpha = {}; this.bubbles = {};
    state.layers = state.layers || {};
  }

  async load() {
    const jobs = [];
    for (const L of this.man.layers) {
      const files = new Set([L.src, ...Object.values(L.levels || {})]);
      for (const f of files) jobs.push(loadImg(this.base + f).then(img => { this.imgs[f] = img; }));
    }
    await Promise.all(jobs);
    // карты альфа-каналов для хит-теста (1/4 разрешения)
    for (const L of this.man.layers) if (L.item) for (const f of new Set([L.src, ...Object.values(L.levels || {})])) this.alpha[f] = this.alphaMap(this.imgs[f]);
    for (const L of this.man.layers) if (L.item) {
      const b = document.createElement('div'); b.className = 'bubble';
      b.innerHTML = '<i></i><b></b><span></span>'; this.canvas.parentElement.append(b); this.bubbles[L.item] = { el: b, key: '' };
    }
    this.resize();
    new ResizeObserver(() => this.resize()).observe(this.canvas.parentElement);
    this.bind();
  }

  alphaMap(img) {
    const w = Math.round(this.CW / 4), h = Math.round(this.CH / 4), c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, w, h);
    const d = g.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
    for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3];
    return { a, w, h };
  }

  start() { const loop = () => { this.draw(); this.raf = requestAnimationFrame(loop); }; this.raf = requestAnimationFrame(loop); }
  setActive(on) { this.active = on; }
  syncItems() {}

  // ---------- вид ----------
  resize() {
    const p = this.canvas.parentElement; this.vw = p.clientWidth; this.vh = p.clientHeight;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = this.vw * this.dpr; this.canvas.height = this.vh * this.dpr;
    this.scale = Math.max((this.vw / this.CW) * (this.man.zoom || 1.2), this.vh / this.CH);
    this.clampCam();
  }
  clampCam() {
    const hw = this.vw / 2 / this.scale, hh = this.vh / 2 / this.scale;
    this.cam.x = Math.max(hw, Math.min(this.CW - hw, this.cam.x));
    this.cam.y = Math.max(hh, Math.min(this.CH - hh, this.cam.y));
    if (hw * 2 >= this.CW) this.cam.x = this.CW / 2;
    if (hh * 2 >= this.CH) this.cam.y = this.CH / 2;
  }
  toCanvas(px, py) { return [(px - this.vw / 2) / this.scale + this.cam.x, (py - this.vh / 2) / this.scale + this.cam.y]; }
  toScreen(cx, cy) { return [(cx - this.cam.x) * this.scale + this.vw / 2, (cy - this.cam.y) * this.scale + this.vh / 2]; }

  // ---------- слои ----------
  layerOf(item) { return this.man.layers.find(l => l.item === item); }
  off(item) { return this.state.layers[item] || { dx: 0, dy: 0, flip: 0 }; }
  srcFor(L) {
    if (!L.levels) return L.src;
    const lv = this.state.levels[L.item]; let best = L.src, bl = 0;
    for (const [k, f] of Object.entries(L.levels)) if (+k <= lv && +k > bl) { bl = +k; best = f; }
    return best;
  }
  foot(L) { const o = this.off(L.item), f = L.foot || L.anchor; return [f[0] * this.CW + o.dx, f[1] * this.CH + o.dy]; }

  withItemTransform(ctx, L) {
    const o = this.off(L.item), ax = (L.anchor ? L.anchor[0] : 0.5) * this.CW;
    ctx.translate(o.dx, o.dy);
    if (o.flip) { ctx.translate(ax, 0); ctx.scale(-1, 1); ctx.translate(-ax, 0); }
  }

  draw() {
    if (!this.active || document.hidden) return;
    const ctx = this.ctx, k = this.dpr * this.scale, t = performance.now() / 1000;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = this.man.bg || '#14222E'; ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    ctx.setTransform(k, 0, 0, k, this.dpr * this.vw / 2 - this.cam.x * k, this.dpr * this.vh / 2 - this.cam.y * k);

    // порядок: статичные слои, затем предметы по глубине (чем ниже «ноги» — тем ближе к зрителю)
    const items = this.man.layers.filter(l => l.item).sort((a, b) => this.foot(a)[1] - this.foot(b)[1]);
    const statics = this.man.layers.filter(l => !l.item && l.blend !== 'screen');
    const glows = this.man.layers.filter(l => !l.item && l.blend === 'screen');
    for (const L of statics) ctx.drawImage(this.imgs[L.src], 0, 0, this.CW, this.CH);
    for (const L of items) {
      ctx.save();
      const dragging = this.drag && this.drag.id === L.item;
      if (dragging) ctx.globalAlpha = this.drag.ok ? 0.9 : 0.55;
      this.withItemTransform(ctx, L);
      if (this.mode === 'arrange' && (dragging || this.selected === L.item)) { ctx.shadowColor = this.drag && !this.drag.ok ? '#ff5a78' : '#b48cff'; ctx.shadowBlur = 28; }
      ctx.drawImage(this.imgs[this.srcFor(L)], 0, 0, this.CW, this.CH);
      ctx.restore();
    }
    ctx.globalCompositeOperation = 'screen';
    for (const L of glows) { ctx.globalAlpha = 1 - (L.pulse || 0) * (0.5 + 0.5 * Math.sin(t * 1.7 + L.src.length)); ctx.drawImage(this.imgs[L.src], 0, 0, this.CW, this.CH); }
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
    this.updateBubbles();
  }

  updateBubbles() {
    for (const L of this.man.layers) {
      if (!L.item) continue;
      const b = this.bubbles[L.item], el = b.el;
      if (this.mode !== 'play') { el.style.opacity = 0; continue; }
      const data = this.hooks.bubble(L.item), key = data.l1 + '|' + data.l2 + '|' + data.hot;
      if (key !== b.key) { b.key = key; el.className = 'bubble' + (data.hot ? ' hot' : ''); el.children[1].textContent = data.l1; el.children[2].textContent = data.l2; }
      const o = this.off(L.item), [sx, sy] = this.toScreen(L.anchor[0] * this.CW + (o.flip ? -o.dx : o.dx), L.anchor[1] * this.CH + o.dy);
      el.style.opacity = 1; el.style.transform = `translate(${sx}px, ${sy}px) translate(-50%, -100%)`;
    }
  }

  // ---------- хит-тест по альфе ----------
  hitTest(px, py) {
    const [cx, cy] = this.toCanvas(px, py);
    const items = this.man.layers.filter(l => l.item).sort((a, b) => this.foot(b)[1] - this.foot(a)[1]); // сверху вниз
    for (const L of items) {
      const o = this.off(L.item), ax = L.anchor[0] * this.CW;
      let x = cx - o.dx; const y = cy - o.dy;
      if (o.flip) x = 2 * ax - x;
      const m = this.alpha[this.srcFor(L)]; if (!m) continue;
      const ix = Math.floor((x / this.CW) * m.w), iy = Math.floor((y / this.CH) * m.h);
      // небольшой допуск: смотрим 3×3 вокруг пикселя
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const X = ix + dx, Y = iy + dy;
        if (X >= 0 && Y >= 0 && X < m.w && Y < m.h && m.a[Y * m.w + X] > 40) return L.item;
      }
    }
    return null;
  }
  screenOf(id) { const L = this.layerOf(id), o = this.off(id); return this.toScreen(L.anchor[0] * this.CW + o.dx, (L.anchor[1] + 0.06) * this.CH + o.dy); }

  // ---------- режим расстановки ----------
  setMode(m) { this.mode = m; this.selected = null; this.ptr = null; this.drag = null; }
  rotateSelected() {
    const id = this.selected; if (!id) return false;
    const o = this.off(id); this.state.layers[id] = { ...o, flip: o.flip ? 0 : 1 };
    this.hooks.onLayout(); return true;
  }
  inFloor(L, o) {
    const f = L.foot || L.anchor;
    return inPoly(f[0] + o.dx / this.CW, f[1] + o.dy / this.CH, this.man.floor || [[0, 0], [1, 0], [1, 1], [0, 1]]);
  }

  bind() {
    const c = this.canvas;
    c.addEventListener('pointerdown', e => {
      c.setPointerCapture(e.pointerId);
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top, hit = this.hitTest(px, py);
      this.ptr = { id: e.pointerId, sx: px, sy: py, moved: false, hit, camStart: { ...this.cam }, drag: null };
      if (this.mode === 'arrange' && hit) { this.selected = hit; this.ptr.drag = { id: hit, start: { ...this.off(hit) } }; this.hooks.onSelect && this.hooks.onSelect(hit); }
    });
    c.addEventListener('pointermove', e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return;
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top;
      if (!p.moved && Math.hypot(px - p.sx, py - p.sy) > 6) p.moved = true;
      if (!p.moved) return;
      if (p.drag) {
        const id = p.drag.id, L = this.layerOf(id), s = p.drag.start;
        const o = { ...s, dx: s.dx + (px - p.sx) / this.scale * (s.flip ? 1 : 1), dy: s.dy + (py - p.sy) / this.scale };
        this.state.layers[id] = o; this.drag = { id, ok: this.inFloor(L, o) };
      } else {
        this.cam.x = p.camStart.x - (px - p.sx) / this.scale; this.cam.y = p.camStart.y - (py - p.sy) / this.scale; this.clampCam();
      }
    });
    const end = e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return; this.ptr = null;
      if (p.drag && p.moved) {
        const id = p.drag.id, ok = this.drag ? this.drag.ok : true; this.drag = null;
        if (ok) this.hooks.onLayout(); else { this.state.layers[id] = p.drag.start; this.hooks.onBlocked && this.hooks.onBlocked(); }
      } else if (!p.moved && e.type !== 'pointercancel') {
        if (this.mode === 'play' && p.hit) this.hooks.onTap(p.hit);
        else if (this.mode === 'arrange') { this.selected = p.hit || null; this.hooks.onSelect && this.hooks.onSelect(this.selected); }
      }
    };
    c.addEventListener('pointerup', end); c.addEventListener('pointercancel', end);
  }
}

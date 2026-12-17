// Изометрическая комната на Canvas: рендер, камера с границами, тапы, режим расстановки.
import { CONFIG } from './config.js';
import { SPRITES, rotateModel, depthSort } from './sprites.js';

const R = CONFIG.room, N = R.size, TW = R.tileW, TH = R.tileH, WH = R.wallH;
const P = (gx, gy, gz = 0) => [((gx - gy) * TW) / 2, ((gx + gy) * TH) / 2 - gz];
const FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif';

function poly(ctx, pts, fill, stroke) {
  ctx.beginPath();
  pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.stroke(); }
}
function shade(hex, m) {
  const n = parseInt(hex.slice(1), 16);
  const c = v => Math.max(0, Math.min(255, (v * m) | 0));
  return `rgb(${c((n >> 16) & 255)},${c((n >> 8) & 255)},${c(n & 255)})`;
}
function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}

function drawBox(ctx, x, y, z, w, d, h, part, t) {
  const f = part.faces || {};
  const col = (k, m) => { let v = f[k]; if (typeof v === 'function') v = v(t); return v || shade(part.c, m); };
  const z1 = z + h;
  if (part.glow) { ctx.shadowColor = part.glow; ctx.shadowBlur = 10; }
  poly(ctx, [P(x, y + d, z1), P(x + w, y + d, z1), P(x + w, y + d, z), P(x, y + d, z)], col('left', 0.85));
  poly(ctx, [P(x + w, y, z1), P(x + w, y + d, z1), P(x + w, y + d, z), P(x + w, y, z)], col('right', 0.62));
  ctx.shadowBlur = 0;
  poly(ctx, [P(x, y, z1), P(x + w, y, z1), P(x + w, y + d, z1), P(x, y + d, z1)], col('top', 1.15));
  ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(...P(x, y + d, z1)); ctx.lineTo(...P(x + w, y + d, z1)); ctx.lineTo(...P(x + w, y, z1));
  ctx.moveTo(...P(x + w, y + d, z1)); ctx.lineTo(...P(x + w, y + d, z));
  ctx.stroke();
}

// ---- Декор на стенах (u — позиция вдоль стены в клетках, z — высота px) ----
const WU = 60; // px на клетку вдоль стены в локальных координатах декора
const DECOR = [
  { wall: 'L', u: 2.3, z: 150, w: 1.4, h: 1.0, kind: 'poster', text: ['FROM $0', 'TO', 'BILLIONS'], color: '#1b1c22' },
  { wall: 'L', u: 4.1, z: 150, w: 1.2, h: 1.6, kind: 'window' },
  { wall: 'L', u: 0.5, z: 185, w: 0.8, h: 0.7, kind: 'chart' },
  { wall: 'R', u: 0.3, z: 190, w: 0.9, h: 1.2, kind: 'poster', text: ['HUSTLE'], color: '#1b1c22' },
  { wall: 'R', u: 1.5, z: 190, w: 0.9, h: 1.2, kind: 'poster', text: ['CODE', '24/7'], color: '#1b1c22' },
  { wall: 'R', u: 2.7, z: 195, w: 0.7, h: 0.7, kind: 'btc' },
  { wall: 'R', u: 4.6, z: 160, w: 2.4, h: 1.3, kind: 'board' },
];

function drawDecor(ctx, dc, t) {
  ctx.save();
  const left = dc.wall === 'L';
  // локальный x растёт вправо по экрану в обоих случаях (текст не зеркалится)
  const [ox, oy] = left ? P(0, dc.u + dc.w, dc.z) : P(dc.u, 0, dc.z);
  ctx.transform(TW / 2 / WU, ((left ? -1 : 1) * TH) / 2 / WU, 0, 1, ox, oy);
  const w = dc.w * WU, h = dc.h * 60;
  // локальный y вниз: рисуем от верхнего края
  if (dc.kind === 'poster') {
    ctx.fillStyle = dc.color; ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(216,180,107,.35)'; ctx.lineWidth = 1; ctx.strokeRect(5, 5, w - 10, h - 10);
    ctx.fillStyle = '#d8b46b';
    ctx.font = `600 ${dc.text.length > 2 ? 14 : 16}px ${FONT}`; ctx.textAlign = 'center';
    dc.text.forEach((s, i) => ctx.fillText(s, w / 2, h / 2 + (i - (dc.text.length - 1) / 2) * 18 + 5));
  } else if (dc.kind === 'chart') {
    ctx.fillStyle = '#1b1c22'; ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = '#d8b46b'; ctx.lineWidth = 2; ctx.beginPath();
    ctx.moveTo(6, h - 8); ctx.lineTo(w * 0.35, h * 0.55); ctx.lineTo(w * 0.55, h * 0.7); ctx.lineTo(w - 6, 8); ctx.stroke();
  } else if (dc.kind === 'btc') {
    ctx.strokeStyle = 'rgba(216,180,107,.7)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(w / 2, h / 2, Math.min(w, h) / 2 - 2, 0, 7); ctx.stroke();
    ctx.fillStyle = '#d8b46b'; ctx.font = `bold 28px ${FONT}`; ctx.textAlign = 'center'; ctx.fillText('₿', w / 2, h / 2 + 10);
  } else if (dc.kind === 'window') {
    ctx.fillStyle = '#4a4c55'; ctx.fillRect(-4, -4, w + 8, h + 8);
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, '#0e1220'); g.addColorStop(0.6, '#1a1830'); g.addColorStop(1, '#10242c');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    const neon = ['#d8b46b', '#7fc8e0', '#d8b46b'];
    for (let i = 0; i < 6; i++) {
      ctx.fillStyle = neon[i % 3]; ctx.globalAlpha = 0.25 + 0.2 * Math.sin(t * 1.2 + i);
      ctx.fillRect(8 + (i % 3) * (w / 3.2), 10 + Math.floor(i / 3) * (h / 2.2), w / 5, h / 5);
    }
    ctx.globalAlpha = 1; ctx.fillStyle = '#4a4c55'; ctx.fillRect(w / 2 - 1.5, 0, 3, h); ctx.fillRect(0, h / 2 - 1.5, w, 3);
  } else if (dc.kind === 'board') {
    ctx.fillStyle = '#4a4c55'; ctx.fillRect(-3, -3, w + 6, h + 6);
    ctx.fillStyle = '#e4e2dc'; ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = '#8a7648'; ctx.lineWidth = 1.5;
    ctx.strokeRect(12, 12, 40, 18); ctx.strokeRect(w - 60, 12, 46, 18); ctx.strokeRect(w / 2 - 20, h - 34, 40, 20);
    ctx.beginPath(); ctx.moveTo(52, 21); ctx.lineTo(w - 60, 21); ctx.moveTo(w / 2, 30); ctx.lineTo(w / 2, h - 34); ctx.stroke();
    ctx.fillStyle = '#6a5a34'; ctx.font = `600 12px ${FONT}`; ctx.textAlign = 'left'; ctx.fillText('Crypto → $', 14, 25);
  }
  ctx.restore();
}

export class Room {
  /**
   * @param {HTMLCanvasElement} canvas
   * @param {object} state  — общий state (layout берётся отсюда)
   * @param {object} hooks  — { onTap(id), onLayout(), bubble(id)->{l1,l2,hot} }
   */
  constructor(canvas, state, hooks) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d');
    this.state = state; this.hooks = hooks;
    this.mode = 'play'; this.selected = null;
    this.cam = { x: 0, y: 0 }; this.scale = 1;
    this.time = 0; this.ptr = null; this.dragPos = null;
    this.cache = new Map();
    this.bounds = { minX: (-N * TW) / 2 - 30, maxX: (N * TW) / 2 + 30, minY: -WH - 70, maxY: N * TH + 120 };
    this.resize();
    this.cam.x = (this.bounds.minX + this.bounds.maxX) / 2;
    this.cam.y = (this.bounds.minY + this.bounds.maxY) / 2;
    this.clampCam();
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement);
    this.bind();
    const loop = ts => { this.time = ts / 1000; this.draw(); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }

  // ---------- геометрия ----------
  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    this.vw = this.canvas.clientWidth; this.vh = this.canvas.clientHeight;
    this.dpr = dpr;
    this.canvas.width = Math.round(this.vw * dpr); this.canvas.height = Math.round(this.vh * dpr);
    this.scale = Math.max(0.7, Math.min(1.1, this.vh / 820));
    this.clampCam();
  }
  clampCam() {
    const b = this.bounds, hw = this.vw / 2 / this.scale, hh = this.vh / 2 / this.scale;
    this.cam.x = b.maxX - b.minX <= 2 * hw ? (b.minX + b.maxX) / 2 : Math.max(b.minX + hw, Math.min(b.maxX - hw, this.cam.x));
    this.cam.y = b.maxY - b.minY <= 2 * hh ? (b.minY + b.maxY) / 2 : Math.max(b.minY + hh, Math.min(b.maxY - hh, this.cam.y));
  }
  toWorld(px, py) { return [(px - this.vw / 2) / this.scale + this.cam.x, (py - this.vh / 2) / this.scale + this.cam.y]; }
  toGrid(wx, wy, z = 0) {
    const a = wx / (TW / 2), b = (wy + z) / (TH / 2);
    return [(a + b) / 2, (b - a) / 2];
  }

  // ---------- модель предмета ----------
  model(id, rot) {
    const key = id + ':' + rot;
    let m = this.cache.get(key);
    if (!m) {
      const s = CONFIG.items[id].size;
      m = rotateModel(SPRITES[id], s.w, s.d, rot);
      this.cache.set(key, m);
    }
    return m;
  }
  rect(id, pos = this.state.layout[id]) { const m = this.model(id, pos.rot); return { x: pos.x, y: pos.y, w: m.w, d: m.d }; }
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
  depthOrder() {
    const boxes = Object.keys(CONFIG.items).map(id => ({ id, ...this.rect(id), z: 0, h: 1 }));
    return depthSort(boxes.map(b => ({ ...b, w: b.w, d: b.d }))).map(b => b.id);
  }

  // ---------- режим ----------
  setMode(m) { this.mode = m; this.selected = null; this.ptr = null; this.dragPos = null; }
  rotateSelected() {
    const id = this.selected; if (!id) return false;
    const pos = this.state.layout[id], old = this.rect(id, pos);
    const rot = (pos.rot + 1) % 4, nm = this.model(id, rot);
    const cx = old.x + old.w / 2, cy = old.y + old.d / 2;
    const bx = Math.round(cx - nm.w / 2), by = Math.round(cy - nm.d / 2);
    const tries = [];
    for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) tries.push([bx + dx, by + dy]);
    tries.sort((a, b) => Math.hypot(a[0] - bx, a[1] - by) - Math.hypot(b[0] - bx, b[1] - by));
    for (const [x, y] of tries) {
      const np = { x, y, rot };
      if (this.canPlace(id, np)) { this.state.layout[id] = np; this.hooks.onLayout(); return true; }
    }
    return false;
  }

  // ---------- hit-test ----------
  hitTest(px, py) {
    const [wx, wy] = this.toWorld(px, py);
    const order = this.depthOrder().reverse();
    for (const id of order) {
      const r = this.rect(id), H = CONFIG.items[id].height;
      for (let k = 0; k <= 4; k++) {
        const [gx, gy] = this.toGrid(wx, wy, (H * k) / 4);
        if (gx >= r.x && gx <= r.x + r.w && gy >= r.y && gy <= r.y + r.d) return id;
      }
    }
    return null;
  }

  // ---------- ввод ----------
  bind() {
    const c = this.canvas;
    c.addEventListener('pointerdown', e => {
      c.setPointerCapture(e.pointerId);
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top;
      const hit = this.hitTest(px, py);
      this.ptr = { id: e.pointerId, sx: px, sy: py, moved: false, hit, camStart: { ...this.cam }, drag: null };
      if (this.mode === 'arrange' && hit) {
        this.selected = hit;
        const [wx, wy] = this.toWorld(px, py), [gx, gy] = this.toGrid(wx, wy);
        const p = this.state.layout[hit];
        this.ptr.drag = { id: hit, off: [p.x - gx, p.y - gy] };
        this.hooks.onSelect && this.hooks.onSelect(hit);
      }
    });
    c.addEventListener('pointermove', e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return;
      const b = c.getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top;
      if (!p.moved && Math.hypot(px - p.sx, py - p.sy) > 6) p.moved = true;
      if (!p.moved) return;
      if (p.drag) {
        const [wx, wy] = this.toWorld(px, py), [gx, gy] = this.toGrid(wx, wy);
        const rot = this.state.layout[p.drag.id].rot;
        const pos = { x: Math.round(gx + p.drag.off[0]), y: Math.round(gy + p.drag.off[1]), rot };
        this.dragPos = { id: p.drag.id, pos, ok: this.canPlace(p.drag.id, pos) };
      } else {
        this.cam.x = p.camStart.x - (px - p.sx) / this.scale;
        this.cam.y = p.camStart.y - (py - p.sy) / this.scale;
        this.clampCam();
      }
    });
    const end = e => {
      const p = this.ptr; if (!p || p.id !== e.pointerId) return;
      this.ptr = null;
      if (e.type === 'pointercancel') { this.dragPos = null; return; }
      if (p.drag && p.moved && this.dragPos) {
        if (this.dragPos.ok) { this.state.layout[this.dragPos.id] = this.dragPos.pos; this.hooks.onLayout(); }
        else this.hooks.onBlocked && this.hooks.onBlocked();
        this.dragPos = null;
      } else if (!p.moved) {
        if (this.mode === 'play' && p.hit) this.hooks.onTap(p.hit);
        else if (this.mode === 'arrange') {
          this.selected = p.hit || null;
          this.hooks.onSelect && this.hooks.onSelect(this.selected);
        }
      }
    };
    c.addEventListener('pointerup', end);
    c.addEventListener('pointercancel', end);
  }

  // ---------- рендер ----------
  draw() {
    const ctx = this.ctx, t = this.time;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    const k = this.dpr * this.scale;
    ctx.setTransform(k, 0, 0, k, this.dpr * this.vw / 2 - this.cam.x * k, this.dpr * this.vh / 2 - this.cam.y * k);
    ctx.lineJoin = 'round';

    this.drawShell(ctx);
    DECOR.forEach(d => drawDecor(ctx, d, t));

    const order = this.depthOrder();
    for (const id of order) this.drawItem(ctx, id, t);
    if (this.mode === 'play') for (const id of order) this.drawBubble(ctx, id);
  }

  drawShell(ctx) {
    // боковые «срезы» пола
    poly(ctx, [P(0, N, 0), P(N, N, 0), P(N, N, -16), P(0, N, -16)], '#101115');
    poly(ctx, [P(N, 0, 0), P(N, N, 0), P(N, N, -16), P(N, 0, -16)], '#0b0c0f');
    // стены
    const gl = ctx.createLinearGradient(...P(0, 0, WH), ...P(0, 0, 0));
    gl.addColorStop(0, '#2c2e36'); gl.addColorStop(1, '#202229');
    poly(ctx, [P(0, 0, WH), P(0, N, WH), P(0, N, 0), P(0, 0, 0)], gl);
    const gr = ctx.createLinearGradient(...P(0, 0, WH), ...P(0, 0, 0));
    gr.addColorStop(0, '#383a43'); gr.addColorStop(1, '#262830');
    poly(ctx, [P(0, 0, WH), P(N, 0, WH), P(N, 0, 0), P(0, 0, 0)], gr);
    // трещины
    ctx.strokeStyle = 'rgba(255,255,255,.035)'; ctx.lineWidth = 1.2; ctx.beginPath();
    [[0.4, 0.8, 0.9, 0.5, 1.2, 0.7], [6.2, 0.9, 6.6, 0.45, 6.5, 0.2]].forEach(([a, b, c2, d, e, f]) => {
      ctx.moveTo(...P(a, 0, 60 + b * 120)); ctx.lineTo(...P(c2, 0, 60 + d * 120)); ctx.lineTo(...P(e, 0, 60 + f * 120));
    });
    ctx.moveTo(...P(0, 6.5, 30)); ctx.lineTo(...P(0, 6.9, 100)); ctx.lineTo(...P(0, 6.6, 170));
    ctx.stroke();
    // плинтус
    poly(ctx, [P(0, 0, 14), P(0, N, 14), P(0, N, 0), P(0, 0, 0)], '#16171c');
    poly(ctx, [P(0, 0, 14), P(N, 0, 14), P(N, 0, 0), P(0, 0, 0)], '#191a20');
    // пол
    for (let gx = 0; gx < N; gx++) for (let gy = 0; gy < N; gy++) {
      poly(ctx, [P(gx, gy), P(gx + 1, gy), P(gx + 1, gy + 1), P(gx, gy + 1)], (gx + gy) % 2 ? '#1d1e24' : '#1a1b20');
    }
    ctx.strokeStyle = this.mode === 'arrange' ? 'rgba(216,180,107,.35)' : 'rgba(255,255,255,.045)';
    ctx.lineWidth = 1; ctx.beginPath();
    for (let i = 0; i <= N; i++) {
      ctx.moveTo(...P(i, 0)); ctx.lineTo(...P(i, N));
      ctx.moveTo(...P(0, i)); ctx.lineTo(...P(N, i));
    }
    ctx.stroke();
    // верхний кант стен
    ctx.strokeStyle = 'rgba(255,255,255,.22)'; ctx.lineWidth = 2; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(...P(0, N, WH)); ctx.lineTo(...P(0, 0, WH)); ctx.lineTo(...P(N, 0, WH)); ctx.stroke();
    ctx.lineCap = 'butt';
  }

  drawItem(ctx, id, t) {
    const dragging = this.dragPos && this.dragPos.id === id;
    const pos = dragging ? this.dragPos.pos : this.state.layout[id];
    const m = this.model(id, pos.rot);
    // подсветка клеток под предметом в режиме расстановки
    if (this.mode === 'arrange') {
      const sel = this.selected === id;
      if (dragging || sel) {
        const ok = dragging ? this.dragPos.ok : true;
        poly(ctx, [P(pos.x, pos.y), P(pos.x + m.w, pos.y), P(pos.x + m.w, pos.y + m.d), P(pos.x, pos.y + m.d)],
          ok ? 'rgba(216,180,107,.28)' : 'rgba(232,115,127,.35)', ok ? '#d8b46b' : '#e8737f');
      }
    }
    const lift = dragging ? 10 : 0;
    if (lift) { ctx.globalAlpha = 0.9; }
    for (const p of m.parts) drawBox(ctx, pos.x + p.x, pos.y + p.y, p.z + lift, p.w, p.d, p.h, p, t);
    ctx.globalAlpha = 1;
  }

  drawBubble(ctx, id) {
    const b = this.hooks.bubble(id); if (!b) return;
    const r = this.rect(id), H = CONFIG.items[id].height;
    const [bx, by] = P(r.x + r.w / 2, r.y + r.d / 2, H + 16);
    ctx.font = `600 12px ${FONT}`;
    const w1 = ctx.measureText(b.l1).width;
    ctx.font = `10px ${FONT}`;
    const w2 = ctx.measureText(b.l2.toUpperCase()).width + b.l2.length * 0.6;
    const w = Math.max(w1, w2) + 24, h = 36, x = bx - w / 2, y = by - h - 10;
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = 16; ctx.shadowOffsetY = 4;
    rrect(ctx, x, y, w, h, 18);
    ctx.fillStyle = 'rgba(14,15,19,.86)'; ctx.fill();
    ctx.shadowColor = 'transparent';
    ctx.strokeStyle = b.hot ? 'rgba(216,180,107,.75)' : 'rgba(255,255,255,.16)'; ctx.lineWidth = 1; ctx.stroke();
    if (b.hot) { ctx.beginPath(); ctx.arc(x + 10, y + 11, 2.5, 0, 7); ctx.fillStyle = '#d8b46b'; ctx.fill(); }
    ctx.textAlign = 'center';
    ctx.font = `600 12px ${FONT}`; ctx.fillStyle = '#f1efe9'; ctx.fillText(b.l1, bx, y + 15);
    ctx.font = `500 9.5px ${FONT}`; ctx.fillStyle = b.hot ? '#f0d9a2' : '#8b8e98';
    if ('letterSpacing' in ctx) ctx.letterSpacing = '1px';
    ctx.fillText(b.l2.toUpperCase(), bx, y + 28);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    ctx.restore();
  }
}

// Рисованная комната из слоёв art/rooms: вещи отдельно, двигаются по полу, провода считаются на лету.
// Геометрия та же, что в roombot/ground.py и roombot/cables.py: u — вправо-вниз, v — влево-вниз, z — вверх, в метрах.
const SLOPE = 264 / 434, M = 150, AX = Math.SQRT1_2, AY = AX * SLOPE, AZ = Math.sqrt(1 - SLOPE * SLOPE), CX = 540, CY = 928;
const FLOOR = [[540, 928], [974, 1175], [541, 1428], [106, 1175]];
const W = 1080, H = 1920, TOP = 420, SIDE = 1080;          // комната целиком и квадрат, где стоят вещи
const K = 1.75;                                           // плотность кэша
export const project = (u, v, z = 0) => [CX + (u - v) * AX * M, CY + (u + v) * AY * M - z * AZ * M];
export const unproject = (x, y, z = 0) => { const s = (y - CY) / (AY * M) + z * AZ / AY, d = (x - CX) / (AX * M); return [(s + d) / 2, (s - d) / 2]; };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };
const loadImg = src => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('нет файла ' + src)); i.src = src; });

/** Наименьший сдвиг, после которого вся опора лежит на полу. */
export function keepInside(pts, margin = 24, back = 5, floor = FLOOR) {
  let dx = 0, dy = 0;
  for (let n = 0; n < 60; n++) {
    let moved = false;
    for (let i = 0; i < 4; i++) {
      const [x0, y0] = floor[i], [x1, y1] = floor[(i + 1) % 4], l = Math.hypot(x1 - x0, y1 - y0), nx = -(y1 - y0) / l, ny = (x1 - x0) / l;
      const gap = Math.min(...pts.map(([x, y]) => (x + dx - x0) * nx + (y + dy - y0) * ny)) - (i === 1 || i === 2 ? margin : back);
      if (gap < -0.05) { dx -= gap * nx; dy -= gap * ny; moved = true; }
    }
    if (!moved) break;
  }
  return [dx, dy];
}

/** Плавная линия через точки (центростремительный Кэтмулл — Ром), не ниже пола. */
export function route(P0) {
  const mix = (a, b, k) => a.map((v, i) => v * k[0] + b[i] * k[1]), dist = (a, b) => Math.max(Math.hypot(...a.map((v, i) => v - b[i])), 1e-6);
  const n = P0.length, P = [P0[0].map((v, i) => 2 * v - P0[1][i]), ...P0, P0[n - 1].map((v, i) => 2 * v - P0[n - 2][i])], out = [];
  for (let i = 0; i + 3 < P.length; i++) {
    const [a, b, c, d] = P.slice(i, i + 4), t0 = 0, t1 = Math.sqrt(dist(a, b)), t2 = t1 + Math.sqrt(dist(b, c)), t3 = t2 + Math.sqrt(dist(c, d)), m = Math.max(3, Math.ceil(dist(b, c) / 0.02));
    const L = (p, q, x, y, t) => mix(p, q, [(y - t) / (y - x), (t - x) / (y - x)]);
    for (let j = 0; j < m; j++) {
      const t = t1 + (t2 - t1) * j / m, A1 = L(a, b, t0, t1, t), A2 = L(b, c, t1, t2, t), A3 = L(c, d, t2, t3, t);
      out.push(L(L(A1, A2, t0, t2, t), L(A2, A3, t1, t3, t), t1, t2, t));
    }
  }
  out.push(P0[n - 1].slice()); out.forEach(p => { p[2] = Math.max(0, p[2]); });
  return out;
}

/** Размытая уменьшенная копия: сияние или тень. ctx.filter в Safari нет, поэтому размываем сами. */
function blurred(src, small, pad, r, pixel) {
  const k = small / src.width, p = Math.ceil(pad * small), c = canvas(small + 2 * p, src.height * k + 2 * p), g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(src, p, p, small, src.height * k);
  const im = g.getImageData(0, 0, c.width, c.height), d = im.data, w = c.width, h = c.height;
  let a = new Float32Array(w * h * 4), any = false;
  for (let i = 0; i < d.length; i += 4) {
    const o = pixel(d[i], d[i + 1], d[i + 2], d[i + 3], ((i >> 2) / w | 0) / h);
    if (o[3] > 0) any = true;
    a[i] = o[0] * o[3]; a[i + 1] = o[1] * o[3]; a[i + 2] = o[2] * o[3]; a[i + 3] = o[3];
  }
  if (!any) return null;
  const pass = (s, sx, sy, n, len) => {
    const t = new Float32Array(s.length);
    for (let l = 0; l < n; l++) for (let ch = 0; ch < 4; ch++) {
      let sum = 0; const at = q => l * sy * 4 + clamp(q, 0, len - 1) * sx * 4 + ch;
      for (let q = -r; q <= r; q++) sum += s[at(q)];
      for (let q = 0; q < len; q++) { t[at(q)] = sum / (2 * r + 1); sum += s[at(q + r + 1)] - s[at(q - r)]; }
    }
    return t;
  };
  for (let n = 0; n < 2; n++) { a = pass(a, 1, w, h, w); a = pass(a, w, 1, w, h); }
  for (let i = 0; i < d.length; i += 4) { const q = a[i + 3]; d[i] = q ? a[i] / q : 0; d[i + 1] = q ? a[i + 1] / q : 0; d[i + 2] = q ? a[i + 2] / q : 0; d[i + 3] = clamp(q * 255, 0, 255); }
  g.putImageData(im, 0, 0);
  return { img: c, pad: p / small };
}
const drawPad = (g, s, x, y, w, h) => g.drawImage(s.img, x - s.pad * w, y - s.pad * w, w * (1 + 2 * s.pad), h + 2 * s.pad * w);

/** Что делает вещь при тапе. */
export const roleOf = id => /^desk_/.test(id) ? 'pc' : /^bay/.test(id) ? 'slot' : /^car_/.test(id) ? 'car' : /^(power_panel|meter)$/.test(id) ? 'miner' : /^bed_/.test(id) ? 'bed' : /^(rig|miner)_/.test(id) ? 'miner' : /^shelf_/.test(id) ? 'kitchen' : /^cat_/.test(id) ? 'cat' : null;

export class IsoRoom {
  /** hooks: { onTap(role), bubble(role)->{l1,l2,hot}, onLayout(), onSelect(key), onBlocked(), onLoad(доля 0..1) } */
  static async create(cv, state, hooks, base = 'art/rooms/') {
    const res = await fetch(base + 'layouts.json'); if (!res.ok) throw new Error('нет layouts.json');
    const r = new IsoRoom(cv, state, hooks, base, await res.json());
    r.bind(); r.resize(); window.addEventListener('resize', () => r.resize());
    await r.open(r.data.rooms[state.room] ? state.room : 'coder');
    r.loop(0); return r;
  }

  constructor(cv, state, hooks, base, data) {
    Object.assign(this, { cv, g: cv.getContext('2d'), state, hooks, base, data, mode: 'play', selected: null, active: true, zoom: 1.12, cam: [CX, 990], ptrs: new Map(), ptr: null, bubbles: {}, dirty: true, last: 0, n: 0 });
    this.items = Object.fromEntries(data.items.map(i => [i.id, i]));
    this.back = canvas(SIDE * K, SIDE * K); this.front = canvas(SIDE * K, SIDE * K); this.wires = canvas(SIDE * K, SIDE * K); this.holos = canvas(SIDE * K, SIDE * K); this.tmp = canvas(512, 512);      // провод рисуем кусочками: маленький холст в разы быстрее
     this.tiny = canvas(108, 108);
  }

  get rooms() { return Object.entries(this.data.rooms).map(([id, r]) => ({ id, title: r.title })); }

  // ---------- загрузка ----------
  async open(name) {
    const turn = this.turn = (this.turn || 0) + 1, R = this.data.rooms[name], ids = [...new Set([...R.wall, ...R.floor, ...R.top].map(q => q.id).concat(R.rig || []))], raw = {}, urls = [['#', R.empty]]; if (R.front) urls.push(['#front', R.front]);
    for (const id of ids) { urls.push([id, this.items[id].image]); if (this.items[id].shadow) urls.push([id + '~', this.items[id].shadow.image]); }
    let n = 0; const step = () => this.hooks.onLoad && turn === this.turn && this.hooks.onLoad(++n / urls.length);
    await Promise.all(urls.map(async ([k, u]) => { raw[k] = await loadImg(this.base + u); step(); }));
    if (turn !== this.turn) return false;
    this.name = name; this.state.room = name; this.R = R; this.empty = raw['#']; this.fore = raw['#front']; this.sprites = {};
    const neon = R.glow > 0;
    for (const id of ids) {
      const it = this.items[id], im = raw[id], t = /neon/.test(id) && it.slot === 'wall' ? [1, 1, 1] : R.lift[id] || R.light;
      const w = Math.min(im.width, Math.round(it.width * 2)), c = canvas(w, im.height * w / im.width), g = c.getContext('2d', { willReadFrequently: true });
      g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, c.width, c.height);
      const px = g.getImageData(0, 0, c.width, c.height), d = px.data;
      for (let i = 0; i < d.length; i += 4) { d[i] *= t[0]; d[i + 1] *= t[1]; d[i + 2] *= t[2]; }     // Uint8Clamped сам ограничит 255
      g.putImageData(px, 0, 0);
      const s = this.sprites[id] = { img: c, px, ratio: c.height / c.width, shadow: raw[id + '~'], soft: null, glow: null };
      if ([...R.top, ...R.wall].some(q => q.id === id) || (R.rig || []).includes(id)) s.soft = blurred(c, 40, .2, 1, (r_, g_, b, a) => [8, 6, 12, a / 255 * .47]);
      const rig = /^rig_/.test(id), desk = id === 'desk_common', lit = /^(meter|desk_garage|bay)/.test(id);
      if (neon || rig || desk || lit) s.glow = blurred(c, 64, .4, 4, neon
        ? (r, g2, b, a) => { const mx = Math.max(r, g2, b), st = mx - Math.min(r, g2, b); return [r, g2, b, a < 200 ? 0 : clamp((mx - 140) / 70, 0, 1) * clamp((st - 65) / 60, 0, 1)]; }
        : (r, g2, b, a, y) => { const mx = Math.max(r, g2, b), st = mx - Math.min(r, g2, b); return [r, g2, b, a < 200 || (lit && (g2 < r * 1.15 || b < r * 1.05)) || (rig && y > .55) || (desk && b < r * 1.05) ? 0 : clamp((st - 38) / 40, 0, 1) * clamp((mx - 105) / 50, 0, 1)]; });
    }
    this.roomGlow = neon ? blurred(this.empty, 120, 0, 3, (r, g2, b) => { const mx = Math.max(r, g2, b), st = mx - Math.min(r, g2, b); return [r, g2, b, clamp((mx - 150) / 70, 0, 1) * clamp((st - 70) / 60, 0, 1)]; }) : null;
    this.home = Object.fromEntries(R.floor.map(f => [f.key, f])); this.selected = null;
    this.syncItems(); this.makeBubbles(); this.hooks.onSelect && this.hooks.onSelect(null);
    return true;
  }

  // ---------- расстановка ----------
  get places() { const p = this.state.places; return p[this.name] || (p[this.name] = {}); }
  // ---------- склад ----------
  get stored() { const p = this.state.stored; return p[this.name] || (p[this.name] = {}); }
  /** Ключ вещи на стене: '|плакат'. Розетка часть комнаты, её не убирают. */
  has(key) { return !this.stored[key]; }
  get keys() { return Object.keys(this.home).filter(k => this.has(k)); }
  get movable() { return [...Object.keys(this.home), ...this.R.wall.filter(w => w.id !== 'wall_socket').map(w => '|' + w.id)]; }
  get storage() { return this.movable.filter(k => !this.has(k)).map(key => { const id = key[0] === '|' ? key.slice(1) : this.home[key].id, r = roleOf(id); return { key, name: this.items[id].name, role: r === 'cat' || r === 'slot' ? null : r, img: this.sprites[id].img }; }); }
  changed() { this.selected = null; this.dirty = true; this.hooks.onSelect && this.hooks.onSelect(null); this.hooks.onLayout(); }
  putAway(key = this.selected) { if (!key || !this.movable.includes(key)) return false; this.stored[key] = 1; this.changed(); return true; }
  clearRoom() { for (const k of this.movable) this.stored[k] = 1; this.changed(); }
  /** Достать со склада: на прежнее место, а если оно занято, на ближайшее свободное. */
  takeOut(key) {
    if (this.has(key)) return false;
    if (key[0] !== '|') {
      const f = this.spot(key), h = this.home[key], own = f.u === h.u && f.v === h.v ? this.homeClash(key) + .01 : 0;
      if (this.clash(f) > Math.max(.2, own)) {
        let best = null, near = 1e9;
        for (let u = .2; u < 4; u += .2) for (let v = .2; v < 4; v += .2) { const n = this.settle({ ...f, u, v }), d = Math.hypot(n.u - f.u, n.v - f.v); if (d < near && this.clash(n) < .02) { best = n; near = d; } }
        if (!best) return false;
        this.places[key] = { u: best.u, v: best.v, flip: best.flip ? 1 : 0 };
      }
    }
    delete this.stored[key]; this.changed(); if (key[0] !== '|') { this.selected = key; this.hooks.onSelect && this.hooks.onSelect(key); } return true;
  }
  homeClash(key) { return this.clash(this.home[key], Object.values(this.home)); }

  spot(key) { const h = this.home[key], p = this.places[key]; return p ? { id: h.id, key, u: p.u, v: p.v, flip: !!p.flip } : h; }
  box(f) {       // прямоугольник картинки на экране и её опора
    const it = this.items[f.id], w = it.width, h = w * this.sprites[f.id].ratio, gr = it.ground, m = x => (f.flip ? 1 - x : x), at = project(f.u, f.v), fx = m(gr.foot[0]), fy = gr.foot[1];
    const out = gr.shape === 'box' ? gr.corners.map(([x, y]) => [at[0] + (m(x) - fx) * w, at[1] + (y - fy) * h])
      : Array.from({ length: 16 }, (_, i) => { const a = gr.shape === 'flat' ? w / 2 : gr.base * w / 2, b = gr.shape === 'flat' ? h / 2 : a * SLOPE, t = i * Math.PI / 8; return [at[0] + a * Math.cos(t), at[1] + b * Math.sin(t)]; });
    return { x: at[0] - fx * w, y: at[1] - fy * h, w, h, at, out };
  }
  settle(f) { const b = this.box(f), [dx, dy] = this.R.outline ? keepInside(b.out, 6, 3, this.R.outline) : keepInside(b.out), [u, v] = unproject(b.at[0] + dx, b.at[1] + dy); return { ...f, u, v }; }
  area(f) { const p = this.box(f).out.map(q => unproject(...q)), u = p.map(q => q[0]), v = p.map(q => q[1]); return [Math.min(...u), Math.min(...v), Math.max(...u), Math.max(...v)]; }
  clash(f, all = this.keys.map(k => this.spot(k))) {     // насколько вещь стоит внутри других, доля меньшей из двух
    const free = id => /^(rug|chair)_/.test(id); if (free(f.id)) return 0;
    const a = this.area(f), S = r => (r[2] - r[0]) * (r[3] - r[1]); let worst = 0;
    for (const o of all) {
      if (o.key === f.key || free(o.id)) continue;
      const b = this.area(o), w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
      if (w > 0 && h > 0) worst = Math.max(worst, w * h / Math.min(S(a), S(b)));
    }
    return worst;
  }
  // ---------- слоты под фермы ----------
  get slots() { return this.R.floor.filter(f => /^bay/.test(f.id)).map(f => f.key); }
  rigOn(key) { const n = this.slots.indexOf(key), on = this.state.rigs[this.name]; return n >= 0 && on && on[key] ? this.R.rig[n % this.R.rig.length] : null; }
  topsOf(key) { const id = this.rigOn(key), t = this.R.top.filter(q => q.on === key); return id ? [...t, { on: key, id, du: 0, dv: 0, z: .045, scale: this.R.rig_scale || 1, foot: true }] : t; }
  syncItems() { this.dirty = true; }
  resetLayout() { this.state.places[this.name] = {}; this.state.stored[this.name] = {}; this.changed(); }
  rotateSelected() {
    if (!this.home[this.selected]) return false;
    const f = this.spot(this.selected), n = this.settle({ ...f, flip: !f.flip });
    if (this.clash(n) > Math.max(.2, this.clash(f) + .01)) return false;
    this.places[f.key] = { u: n.u, v: n.v, flip: n.flip ? 1 : 0 }; this.dirty = true; this.hooks.onLayout(); return true;
  }
  async setRoom(name) { const ok = await this.open(name); if (ok) this.hooks.onLayout(); return ok; }
  setMode(m) { this.mode = m; this.selected = null; }
  setActive(on) { this.active = on; }

  // ---------- сборка кадра ----------
  compose() {
    this.dirty = false; const R = this.R, ops = [], things = [], topH = (id, b) => (b.h - b.w * SLOPE) / (AZ * M); this.hits = []; this.glows = []; this.cat = null;
    for (const w of R.wall) {
      if (!this.has('|' + w.id)) continue;
      const it = this.items[w.id], s = this.sprites[w.id], iso = it.iso, ww = Math.round(it.width * w.scale), hh = ww * s.ratio / (iso ? 1 : .866), drop = iso ? 0 : ww * SLOPE, L = w.side === 'left';
      const x = CX + (L ? -1 : 1) * w.along * AX * M - ww / 2, y = CY + w.along * AY * M - w.height * AZ * M - (hh + drop) / 2;
      const skew = (g, fn) => { g.save(); g.transform(1, iso ? 0 : L ? -SLOPE : SLOPE, 0, 1, x, y + (L ? drop : 0)); fn(); g.restore(); };
      ops.push(g => { skew(g, () => drawPad(g, s.soft, 4, 5, ww, hh)); skew(g, () => g.drawImage(s.img, 0, 0, ww, hh)); });
      if (w.id !== 'wall_socket') this.hits.push({ key: '|' + w.id, id: w.id, s, x, y, w: ww, h: hh, tilt: iso ? 0 : L ? -SLOPE : SLOPE, drop: L ? drop : 0 });
      if (s.glow) this.glows.push({ role: null, draw: g => skew(g, () => drawPad(g, s.glow, 0, 0, ww, hh)) });
    }
    const list = this.keys.map(k => { const f = this.spot(k); return { f, b: this.box(f) }; })
      .sort((p, q) => (/^rug_/.test(p.f.id) ? 0 : 1) - (/^rug_/.test(q.f.id) ? 0 : 1) || p.b.at[1] - q.b.at[1]);
    const mirror = (g, on, x, w, fn) => { g.save(); if (on) { g.translate(2 * x + w, 0); g.scale(-1, 1); } fn(); g.restore(); };
    const cut = (s, x, y, w, h, flip) => g => mirror(g, flip, x, w, () => g.drawImage(s.img, x, y, w, h));
    for (const { f, b } of list) {
      const it = this.items[f.id], s = this.sprites[f.id], pad = it.shadow.pad * b.w, body = cut(s, b.x, b.y, b.w, b.h, f.flip);
      ops.push(g => mirror(g, f.flip, b.x, b.w, () => g.drawImage(s.shadow, b.x - pad, b.y - pad, b.w + 2 * pad, b.h + 2 * pad)));
      if (/^cat_/.test(f.id)) { this.cat = { at: ops.length, body, x: b.x + b.w / 2, y: b.y + b.h, top: b.y }; } else ops.push(body);
      this.hits.push({ key: f.key, id: f.id, s, x: b.x, y: b.y, w: b.w, h: b.h, flip: f.flip });
      if (s.glow) this.glows.push({ role: roleOf(f.id), draw: g => mirror(g, f.flip, b.x, b.w, () => drawPad(g, s.glow, b.x, b.y, b.w, b.h)) });
      const uv = b.out.map(q => unproject(...q)), zt = /^desk/.test(f.id) ? .775 : /^(stand|rig|miner|shelf|bay|box|car|workbench)/.test(f.id) ? topH(f.id, b) : /^bed/.test(f.id) ? .5 : 9;
      if (!/^rug_/.test(f.id)) things.push({ k: f.key, box: [Math.max(...uv.map(q => q[0])), Math.max(...uv.map(q => q[1])), zt], draw: body, r: [b.x, b.y, b.w, b.h] });
      for (const t of this.topsOf(f.key)) {
        const q = this.items[t.id], ts = this.sprites[t.id], w = q.width * t.scale, h = w * ts.ratio, z = t.z || topH(f.id, b), swap = f.flip !== this.home[f.key].flip, u = f.u + (swap ? t.dv : t.du), v = f.v + (swap ? t.du : t.dv);
        const p = project(u, v, z), x = p[0] - w / 2, y = t.foot ? p[1] - h * q.ground.foot[1] : p[1] - h + w * .25, a = w / 2 / M * .9, tb = cut(ts, x, y, w, h, false);
        ops.push(g => drawPad(g, ts.soft, x + 2, y + 2, w, h));
        if (/^cat_/.test(t.id)) { this.cat = { at: ops.length, body: tb, x: x + w / 2, y: y + h, top: y }; } else ops.push(tb);
        this.hits.push({ key: f.key, id: t.id, s: ts, x, y, w, h, flip: false });
        if (ts.glow) this.glows.push({ role: roleOf(t.id), draw: g => drawPad(g, ts.glow, x, y, w, h) });
        things.push({ k: f.key + '/' + t.id, box: [u + a, v + a, 9], draw: tb, r: [x, y, w, h] });
      }
    }
    const paint = (c, part, bg) => { const g = c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, c.width, c.height); g.setTransform(K, 0, 0, K, 0, -TOP * K); g.imageSmoothingQuality = 'high'; if (bg) g.drawImage(this.empty, 0, 0, W, H); part.forEach(o => o(g)); };
    const at = this.cat ? this.cat.at : ops.length;
    paint(this.back, ops.slice(0, at), true); paint(this.front, ops.slice(at), false); this.holo(things); if (!(this.ptr && this.ptr.moved && this.n++ % 3)) this.cables(things);
  }

  /** Конец провода едет вместе с вещью; середина плавно догоняет. */
  bend(c) {
    const own = id => this.home[id] ? id : (this.R.top.find(t => t.id === id) || {}).on, n = c.line.length;
    const shift = (id, p) => { const k = own(id); if (!k) return [0, 0]; const h = this.home[k], f = this.spot(k), a = p[0] - h.u, b = p[1] - h.v, sw = f.flip !== h.flip; return [f.u + (sw ? b : a) - p[0], f.v + (sw ? a : b) - p[1]]; };
    const A = shift(c.from, c.line[0]), B = shift(c.to, c.line[n - 1]); if (![...A, ...B].some(v => Math.abs(v) > .001)) return c.line;
    const len = [0]; for (let i = 1; i < n; i++) len.push(len[i - 1] + Math.hypot(...c.line[i].map((v, j) => v - c.line[i - 1][j])));
    const L = len[n - 1];
    return c.line.map((p, i) => { const t = clamp((len[i] / L - .12) / .76, 0, 1), k = t * t * (3 - 2 * t), q = p.slice(); q[0] += A[0] * (1 - k) + B[0] * k; q[1] += A[1] * (1 - k) + B[1] * k; if (q[2] < .3 && i && i < n - 1) { q[0] = clamp(q[0], .04, 3.84); q[1] = clamp(q[1], .04, 3.84); } return q; });
  }

  cables(things) {
    const out = this.wires.getContext('2d'), tmp = this.tmp.getContext('2d'), S = this.tiny.getContext('2d', { willReadFrequently: true });
    out.setTransform(1, 0, 0, 1, 0, 0); out.clearRect(0, 0, this.wires.width, this.wires.height); S.drawImage(this.back, 0, 0, 108, 108); S.drawImage(this.front, 0, 0, 108, 108); const lum = S.getImageData(0, 0, 108, 108).data;
    const owner = id => this.home[id] ? id : (this.R.top.find(t => t.id === id) || {}).on;
    for (const c of this.R.cables) {
      if ([c.from, c.to].some(id => owner(id) && !this.has(owner(id)))) continue;       // нет вещи, нет и провода
      const line = route(this.bend(c)), n = line.length, at = line.map(p => project(...p)), mine = k => id => id !== undefined && !c.behind.includes(id) && (k === id || k.startsWith(id + '/') || k.endsWith('/' + id));
      const cover = line.map((p, i) => things.filter(t => {
        const b = t.box, z = c.behind.includes(t.k) ? 9 : b[2]; if (!(p[0] < b[0] - .005 && p[1] < b[1] - .005 && p[2] < z - .005)) return false;
        return !((i < 13 && mine(t.k)(c.from)) || (i >= n - 13 && mine(t.k)(c.to)));
      }));
      const same = (a, b) => a.length === b.length && a.every((q, i) => q === b[i]);
      for (let i = 0; i < n - 1;) {
        let j = i; while (j < n - 1 && same(cover[j], cover[i]) && j - i < 40) j++;
        const from = Math.max(0, i - 1), pts = at.slice(from, j + 1), xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), m = 16, bx = Math.min(...xs) - m, by = Math.min(...ys) - m, bw = Math.max(...xs) - bx + m, bh = Math.max(...ys) - by + m;
        const Q = [Math.floor(bx * K), Math.floor((by - TOP) * K), Math.ceil(bw * K), Math.ceil(bh * K)];
        tmp.setTransform(1, 0, 0, 1, 0, 0); tmp.globalCompositeOperation = 'source-over'; tmp.clearRect(0, 0, 512, 512); tmp.setTransform(K, 0, 0, K, -Q[0], -TOP * K - Q[1]); tmp.lineCap = 'round'; tmp.lineJoin = 'round';
        const mid = pts[pts.length >> 1], li = (clamp((mid[1] - TOP) / 10 | 0, 0, 107) * 108 + clamp(mid[0] / 10 | 0, 0, 107)) * 4, l = lum[li] * .3 + lum[li + 1] * .59 + lum[li + 2] * .11, sh = c.glow ? 1 : clamp(.38 + l / 125, .42, 1.05);
        const stroke = (style, w, dx = 0, dy = 0) => { tmp.strokeStyle = style; tmp.lineWidth = w; tmp.beginPath(); pts.forEach((p, q) => tmp[q ? 'lineTo' : 'moveTo'](p[0] + dx, p[1] + dy)); tmp.stroke(); };
        const rgb = (f, a = 1) => `rgba(${c.color.map(v => Math.round(clamp(f(v) * sh, 0, 255))).join()},${a})`;
        if (Math.min(...line.slice(from, j + 1).map(p => p[2])) < .03) { stroke('rgba(8,5,10,.16)', c.width + 4, 1.5, 3); stroke('rgba(8,5,10,.4)', c.width + 1.2, 1.2, 2.2); }
        if (c.glow) { stroke(rgb(v => v, .1 * c.glow), c.width + 14); stroke(rgb(v => v, .16 * c.glow), c.width + 8); stroke(rgb(v => v, .25 * c.glow), c.width + 4); }
        stroke(rgb(v => v * .3), c.width); stroke(rgb(v => v), c.width - 1.2, -.2, -.25); stroke(rgb(v => v + (255 - v) * (c.glow ? .45 : .28), c.glow ? .8 : .6), .7, -.3, -c.width * .2);
        const over = cover[i].filter(({ r }) => r[0] < bx + bw && r[0] + r[2] > bx && r[1] < by + bh && r[1] + r[3] > by);
        if (over.length) { tmp.save(); tmp.beginPath(); tmp.rect(bx, by, bw, bh); tmp.clip(); tmp.globalCompositeOperation = 'destination-out'; over.forEach(t => t.draw(tmp)); tmp.restore(); }
        out.setTransform(1, 0, 0, 1, 0, 0); out.drawImage(this.tmp, 0, 0, Q[2], Q[3], ...Q); i = j;
      }
      out.setTransform(K, 0, 0, K, 0, -TOP * K); out.lineCap = 'round';
      [0, 1].forEach(e => {
        const q = e ? at.slice(-5).reverse() : at.slice(0, 5), [x, y] = q[0], jack = c.jacks[e], plug = c.plugs[e];
        if (jack) { const k = jack === 'L' ? SLOPE : -SLOPE; [[4.4, '#0c0b0f'], [3.5, '#605d5c'], [2.7, '#1a191f']].forEach(([r, col]) => { out.fillStyle = col; out.beginPath(); [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([a, b], n2) => out[n2 ? 'lineTo' : 'moveTo'](x + a * r, y + b * r + a * r * k)); out.fill(); }); }
        const cord = (col, w, m) => { out.strokeStyle = col; out.lineWidth = w; out.beginPath(); q.slice(0, m).forEach((p, n2) => out[n2 ? 'lineTo' : 'moveTo'](...p)); out.stroke(); };
        if (plug === 'S') { cord('#0e0d11', c.width + 1.6, 5); [[5.2, 3.6, 0, '#09080c'], [4.2, 2.6, 0, '#222127'], [3.6, 2, 1.6, '#3e3c44']].forEach(([a, b, up, col]) => { out.fillStyle = col; out.beginPath(); out.ellipse(x, y - up, a, b, 0, 0, 7); out.fill(); }); }
        else if (plug) { cord('#0a090d', c.width + 2.6, 3); cord('#2c2b32', c.width + 1, 3); }
      });
    }
  }

  // ---------- кадр ----------
  get scale() { return Math.max(this.vw / W, this.vh / H) * this.zoom; }
  resize() { this.dpr = Math.min(window.devicePixelRatio || 1, 2.5); this.vw = this.cv.clientWidth || innerWidth; this.vh = this.cv.clientHeight || innerHeight; this.cv.width = Math.round(this.vw * this.dpr); this.cv.height = Math.round(this.vh * this.dpr); this.clampCam(); }
  clampCam() { const k = this.scale, a = this.vw / 2 / k, b = this.vh / 2 / k; this.cam = [a * 2 >= W ? W / 2 : clamp(this.cam[0], a, W - a), b * 2 >= H ? H / 2 : clamp(this.cam[1], b, H - b)]; }
  toStage(px, py) { return [(px - this.vw / 2) / this.scale + this.cam[0], (py - this.vh / 2) / this.scale + this.cam[1]]; }
  toScreen(x, y) { return [(x - this.cam[0]) * this.scale + this.vw / 2, (y - this.cam[1]) * this.scale + this.vh / 2]; }
  loop(t) {
    requestAnimationFrame(q => this.loop(q)); const drag = this.ptr && this.ptr.moved;
    if (!this.active || document.hidden || !this.R || (!drag && t - this.last < 31)) return;
    this.last = t; if (this.dirty) this.compose(); this.draw(t / 1000);
  }
  draw(t) {
    const g = this.g, k = this.scale * this.dpr, box = [0, TOP, SIDE, SIDE];
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#22303f'; g.fillRect(0, 0, this.cv.width, this.cv.height);
    g.setTransform(k, 0, 0, k, this.cv.width / 2 - this.cam[0] * k, this.cv.height / 2 - this.cam[1] * k); g.imageSmoothingQuality = 'high';
    g.drawImage(this.empty, 0, 0, W, H); g.drawImage(this.back, ...box);
    if (this.cat) { const q = 1 + .013 * Math.sin(t * 1.9); g.save(); g.translate(0, this.cat.y); g.scale(1, q); g.translate(0, -this.cat.y); this.cat.body(g); g.restore(); }
    g.drawImage(this.front, ...box); g.drawImage(this.wires, ...box); if (this.fore) g.drawImage(this.fore, ...box);
    if (this.mode === 'play') { g.save(); g.globalCompositeOperation = 'screen'; g.globalAlpha = .8 + .2 * Math.sin(t * 2.2); g.drawImage(this.holos, ...box); g.restore(); }
    g.globalCompositeOperation = 'screen';
    if (this.roomGlow) { g.globalAlpha = .75; g.drawImage(this.roomGlow.img, 0, 0, W, H); }
    this.glows.forEach((o, i) => { g.globalAlpha = o.role === 'miner' ? .8 + .2 * Math.sin(t * 5 + i) : o.role === 'pc' ? .72 + .06 * Math.sin(t * 2.3 + i) + (Math.sin(t * 13) > .97 ? -.12 : 0) : .75; o.draw(g); });
    for (const l of this.R.lights) { const [x, y] = project(...l.at), r = l.radius * 1.5, q = g.createRadialGradient(0, 0, 0, 0, 0, r), c = l.color.join(); q.addColorStop(0, `rgba(${c},${l.power})`); q.addColorStop(.5, `rgba(${c},${l.power * .55})`); q.addColorStop(1, `rgba(${c},0)`); g.globalAlpha = 1; g.save(); g.translate(x, y); g.scale(1, .7); g.fillStyle = q; g.fillRect(-r, -r, 2 * r, 2 * r); g.restore(); }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    for (const [y0, y1] of [[455, 330], this.fore ? [1525, 1600] : [1445, 1530]]) {        // фон плавно уходит в ровный цвет, без полос по краю рисунка
      const q = g.createLinearGradient(0, y0, 0, y1); q.addColorStop(0, 'rgba(27,40,54,0)'); q.addColorStop(1, 'rgb(27,40,54)');
      g.fillStyle = q; y1 < y0 ? g.fillRect(0, 0, W, y0) : g.fillRect(0, y0, W, H - y0);
    }
    if (this.cat) for (let i = 0; i < 3; i++) { const p = (t * .28 + i / 3) % 1; g.globalAlpha = Math.sin(p * Math.PI) * .85; g.fillStyle = '#e8ecff'; g.font = `600 ${11 + 9 * p}px system-ui,sans-serif`; g.fillText('z', this.cat.x + 14 + 18 * p + 4 * Math.sin(p * 9), this.cat.top + 6 - 42 * p); }
    g.globalAlpha = 1;
    const pic = this.mode === 'arrange' && this.selected && this.selected[0] === '|' && this.hits.find(h => h.key === this.selected);
    if (pic) { const y = pic.y + pic.drop, d = pic.w * pic.tilt; g.strokeStyle = '#8fe3ff'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(pic.x, y); g.lineTo(pic.x + pic.w, y + d); g.lineTo(pic.x + pic.w, y + d + pic.h); g.lineTo(pic.x, y + pic.h); g.closePath(); g.stroke(); }
    if (this.mode === 'arrange' && this.home[this.selected]) {       // выбранная вещь: рамка опоры на полу
      const f = this.spot(this.selected), bad = this.ptr && this.ptr.bad, a = this.area(f), q = [[a[0], a[1]], [a[2], a[1]], [a[2], a[3]], [a[0], a[3]]].map(e => project(...e));
      g.strokeStyle = bad ? '#ff5a78' : '#8fe3ff'; g.fillStyle = bad ? 'rgba(255,90,120,.22)' : 'rgba(143,227,255,.16)'; g.lineWidth = 2.5; g.beginPath(); q.forEach((e, i) => g[i ? 'lineTo' : 'moveTo'](...e)); g.closePath(); g.fill(); g.stroke();
    }
    this.placeBubbles();
  }

  /** Голубая голограмма над пустым слотом: рисуется один раз, ближние вещи её закрывают. */
  holo(order) {
    const out = this.holos.getContext('2d'), g = this.tmp.getContext('2d'); out.setTransform(1, 0, 0, 1, 0, 0); out.clearRect(0, 0, this.holos.width, this.holos.height);
    for (const key of this.slots) {
      if (!this.has(key) || this.rigOn(key)) continue;
      const f = this.spot(key), b = this.box(f), r = this.items[f.id].width / (4 * AX * M) * .56, c = [[-r, -r], [r, -r], [r, r], [-r, r]].map(([a, d]) => [f.u + a, f.v + d]);
      const X = Math.floor((b.x - 6) * K), Y = Math.floor((b.y - 80 - TOP) * K); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, 512, 512); g.setTransform(K, 0, 0, K, -X, -TOP * K - Y);
      for (const [p, q, a] of [[c[0], c[1], .16], [c[3], c[0], .16], [c[1], c[2], .26], [c[2], c[3], .26]]) {
        const A = project(...p, .05), B = project(...q, .05), C = project(...q, .5), D = project(...p, .5), l = g.createLinearGradient(0, (A[1] + B[1]) / 2, 0, (C[1] + D[1]) / 2);
        l.addColorStop(0, `rgba(90,215,255,${a * 1.6})`); l.addColorStop(1, 'rgba(90,215,255,0)'); g.fillStyle = l; g.beginPath(); [A, B, C, D].forEach((e, n) => g[n ? 'lineTo' : 'moveTo'](...e)); g.fill();
        g.strokeStyle = l; g.lineWidth = 1.6; g.beginPath(); g.moveTo(...D); g.lineTo(...A); g.stroke(); g.strokeStyle = 'rgba(150,235,255,.75)'; g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.stroke();
      }
      g.globalCompositeOperation = 'destination-out'; order.slice(order.findIndex(t => t.k === key) + 1).forEach(t => t.draw(g));
      g.globalCompositeOperation = 'source-over'; out.drawImage(this.tmp, X, Y);
    }
  }

  // ---------- плашки ----------
  makeBubbles() {
    Object.values(this.bubbles).forEach(b => b.el.remove()); this.bubbles = {};
    for (const f of [...[...this.R.floor].reverse(), ...this.R.wall]) {
      const kind = roleOf(f.id), role = kind === 'slot' ? 'slot:' + f.key : kind; if (!role || role === 'cat' || this.bubbles[role]) continue;
      const el = document.createElement('div'); el.className = kind === 'slot' ? 'bubble slot' : 'bubble'; const i = document.createElement('i'), b = document.createElement('b'), s = document.createElement('span'); el.append(i, b, s); this.cv.parentElement.append(el);
      this.bubbles[role] = { el, b, s };
    }
  }
  placeBubbles() {
    for (const [role, q] of Object.entries(this.bubbles)) {
      const slot = role.startsWith('slot:') && role.slice(5), pin = !slot && (this.hits || []).find(h => h.key[0] === '|' && roleOf(h.id) === role);
      const at = slot ? this.has(slot) && !this.rigOn(slot) && { key: slot } : this.R.floor.filter(f => roleOf(f.id) === role && this.has(f.key)).pop() || pin, show = this.mode === 'play' && at; q.el.style.opacity = show ? 1 : 0; if (!show) continue;
      const d = this.hooks.bubble(slot ? 'slot' : role, slot), b = at === pin ? pin : this.box(this.spot(at.key)), [x, y] = this.toScreen(b.x + b.w / 2, b.y + (role === 'bed' ? b.h * .3 : slot ? b.h * .22 : 0));
      if (q.b.textContent !== d.l1) q.b.textContent = d.l1; if (q.s.textContent !== d.l2) q.s.textContent = d.l2; q.el.classList.toggle('hot', !!d.hot);
      q.el.style.transform = `translate(${x}px,${y - 8}px) translate(-50%,-100%)`;
    }
  }

  // ---------- касания ----------
  hit(px, py) {
    if (!this.hits) return null; const [x, y] = this.toStage(px, py); let near = null;
    for (const h of [...this.hits].reverse()) for (const r of [0, 9]) {      // сначала точно по рисунку, потом с запасом под палец
      if (r && near) continue;
      for (const [dx, dy] of r ? [[r, 0], [-r, 0], [0, r], [0, -r]] : [[0, 0]]) {
        let a = (x + dx - h.x) / h.w; const b = (y + dy - h.y - (h.tilt ? h.drop + h.tilt * (x + dx - h.x) : 0)) / h.h; if (a < 0 || a >= 1 || b < 0 || b >= 1) continue; if (h.flip) a = 1 - a - 1e-6;
        const i = ((b * h.s.px.height | 0) * h.s.px.width + (a * h.s.px.width | 0)) * 4 + 3; if (h.s.px.data[i] > 90) { if (!r) return h; near = near || h; }
      }
    }
    return near;
  }
  bind() {
    const c = this.cv, pos = e => { const b = c.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
    const gap = () => { const [a, b] = [...this.ptrs.values()]; return [Math.hypot(a[0] - b[0], a[1] - b[1]), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; };
    const undo = p => { if (p && p.drag) { if (p.before) this.places[p.drag.key] = p.before; else delete this.places[p.drag.key]; this.dirty = true; } };
    c.addEventListener('pointerdown', e => {
      try { c.setPointerCapture(e.pointerId); } catch (_) { /* уже отпущен */ } const q = pos(e); this.ptrs.set(e.pointerId, q);
      if (this.ptrs.size === 2) { undo(this.ptr); this.ptr = null; const [d, x, y] = gap(); this.pinch = { d, zoom: this.zoom, at: this.toStage(x, y) }; return; }
      if (this.ptrs.size > 1 || !this.R) return;
      const h = this.hit(...q); this.ptr = { id: e.pointerId, s: q, cam: this.cam.slice(), hit: h, moved: false };
      if (this.mode === 'arrange' && h) { this.selected = h.key; const f = this.home[h.key] && this.spot(h.key); if (f) { this.ptr.drag = { ...f }; this.ptr.before = this.places[h.key] && { ...this.places[h.key] }; this.ptr.start = this.clash(this.ptr.drag); } this.hooks.onSelect && this.hooks.onSelect(h.key); }
    });
    c.addEventListener('pointermove', e => {
      if (!this.ptrs.has(e.pointerId)) return; const q = pos(e); this.ptrs.set(e.pointerId, q);
      if (this.pinch && this.ptrs.size === 2) { const [d, x, y] = gap(), z = this.pinch; this.zoom = clamp(z.zoom * d / z.d, 1, 3); const now = this.toStage(x, y); this.cam = [this.cam[0] + z.at[0] - now[0], this.cam[1] + z.at[1] - now[1]]; this.clampCam(); return; }
      const p = this.ptr; if (!p || p.id !== e.pointerId) return; const dx = (q[0] - p.s[0]) / this.scale, dy = (q[1] - p.s[1]) / this.scale;
      if (!p.moved && Math.hypot(q[0] - p.s[0], q[1] - p.s[1]) > 6) p.moved = true; if (!p.moved) return;
      if (p.drag) {
        const a = project(p.drag.u, p.drag.v), [u, v] = unproject(a[0] + dx, a[1] + dy), n = this.settle({ ...p.drag, u, v });
        this.places[n.key] = { u: n.u, v: n.v, flip: n.flip ? 1 : 0 }; p.bad = this.clash(n) > Math.max(.2, p.start + .01); this.dirty = true;
      } else { this.cam = [p.cam[0] - dx, p.cam[1] - dy]; this.clampCam(); }
    });
    const end = e => {
      if (!this.ptrs.delete(e.pointerId)) return; if (this.pinch) { if (!this.ptrs.size) this.pinch = null; return; }
      const p = this.ptr; if (!p || p.id !== e.pointerId) return; this.ptr = null;
      if (e.type === 'pointercancel') { undo(p); return; }
      if (p.drag && p.moved) { if (p.bad) { undo(p); this.hooks.onBlocked && this.hooks.onBlocked(); } else this.hooks.onLayout(); this.dirty = true; }
      else if (!p.moved) {
        if (this.mode === 'play') { const r = p.hit && (roleOf(p.hit.id) || roleOf((this.home[p.hit.key] || p.hit).id)); if (r) this.hooks.onTap(r === 'slot' && this.rigOn(p.hit.key) ? 'miner' : r, p.hit.key); }
        else if (!p.hit) { this.selected = null; this.hooks.onSelect && this.hooks.onSelect(null); }
      }
    };
    c.addEventListener('pointerup', end); c.addEventListener('pointercancel', end);
  }
}

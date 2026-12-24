// Состояние и сохранение в localStorage.
import { CONFIG } from './config.js';
import { advance } from './logic.js';

export function createState() {
  return {
    v: 2,
    balance: CONFIG.start.balance,
    buffer: CONFIG.start.buffer,
    room: 'studio',             // открытая комната
    rigs: {},                   // фермы, поставленные в слоты {комната:{слот:1}}
    stored: {},                 // склад {комната:{вещь:1}}
    places: {},                 // расстановка {комната:{вещь:{u,v,flip,back} или {side,along,height}}}
    skins: {},                  // выбранный вариант вещи {комната:{вещь:id}}
    extra: {},                  // вещи из магазина {комната:{ключ:{id,...место}}}
    looks: {},                  // стены и пол {комната:{wall,floor}}
    pendingReward: 0,           // награда мини-игры, ещё не забранная
    lastTs: Date.now(),         // момент последнего пересчёта (для офлайн-прогресса)
  };
}

const obj = o => (o && typeof o === 'object' ? o : {});
const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
const lim = (v, a, b) => Math.min(b, Math.max(a, v));
const place = o => !o ? null : Number.isFinite(o.u) && Number.isFinite(o.v) ? { u: lim(o.u, 0, 4.2), v: lim(o.v, 0, 4.2), flip: o.flip ? 1 : 0, back: o.back ? 1 : 0 }
  : /^(left|right)$/.test(o.side) && Number.isFinite(o.along) && Number.isFinite(o.height) ? { side: o.side, along: lim(o.along, 0, 4.2), height: lim(o.height, 0, 2.6) } : null;
/** {комната:{ключ:значение}} с проверкой каждого значения. */
const table = (src, fn) => Object.fromEntries(Object.entries(obj(src)).map(([room, all]) => [room, Object.fromEntries(Object.entries(obj(all)).map(([k, v]) => [k, fn(v)]).filter(e => e[1]))]));

/** Старое сохранение: монеты за уровни и лишние фермы возвращаем, расстановку гаража оставляем. */
function fromV1(s, base) {
  const old = { miner: [80, 1.6], bed: [100, 1.7], kitchen: [90, 1.65], pc: [120, 1.8] };
  for (const [id, [b, g]] of Object.entries(old)) for (let l = 1; l < lim(num(obj(s.levels)[id], 1), 1, 10); l++) base.balance += Math.round(b * Math.pow(g, l - 1));
  let rooms = 0;
  for (const [room, all] of Object.entries(base.rigs)) if (room !== 'garage') { rooms += Object.keys(all).length; delete base.rigs[room]; }
  const total = n => Array.from({ length: n }, (_, i) => Math.round(CONFIG.slots.base * Math.pow(CONFIG.slots.growth, i))).reduce((a, b) => a + b, 0);
  const keep = Math.min(2, rooms), garage = Object.keys(obj(base.rigs.garage)).length;
  if (keep) base.rigs.studio = Object.fromEntries(['slot2', 'slot3'].slice(0, keep).map(k => [k, 1]));
  base.balance += total(garage + rooms) - total(garage + keep);
  for (const k of ['places', 'stored']) for (const room of Object.keys(base[k])) if (room !== 'garage') delete base[k][room];
  if (base.room !== 'garage') base.room = 'studio';
}

export function loadState() {
  const base = createState();
  try {
    const raw = localStorage.getItem(CONFIG.saveKey);
    if (!raw) return base;
    const s = JSON.parse(raw);
    base.balance = Math.max(0, num(s.balance, base.balance));
    base.buffer = Math.max(0, num(s.buffer, base.buffer));
    base.pendingReward = Math.max(0, num(s.pendingReward, 0));
    base.lastTs = num(s.lastTs, Date.now());
    if (typeof s.room === 'string') base.room = s.room;
    base.rigs = table(s.rigs, v => (v ? 1 : 0)); base.stored = table(s.stored, v => (v ? 1 : 0)); base.places = table(s.places, place);
    base.skins = table(s.skins, v => typeof v === 'string' && v); base.looks = table(s.looks, v => typeof v === 'string' && v);
    base.extra = table(s.extra, v => { const p = place(v); return p && typeof v.id === 'string' && { id: v.id, ...p }; });
    if (s.v !== 2) fromV1(s, base);
  } catch (e) { console.warn('save load failed', e); }
  return base;
}

export function saveState(s) {
  try { localStorage.setItem(CONFIG.saveKey, JSON.stringify(s)); } catch (e) { /* storage full / disabled */ }
}

export function resetSave() {
  try { localStorage.removeItem(CONFIG.saveKey); } catch (e) { /* ignore */ }
}

/** Пересчитать прошедшее реальное время. Возвращает {dt, before} для отчёта. */
export function catchUp(s, now = Date.now()) {
  const dt = (now - s.lastTs) / 1000;
  s.lastTs = now;                // часы назад → просто не двигаем время
  if (dt <= 0) return { dt: 0 };
  const before = { balance: s.balance, buffer: s.buffer };
  advance(s, dt);
  return { dt, before };
}

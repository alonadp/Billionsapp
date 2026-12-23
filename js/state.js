// Состояние и сохранение в localStorage.
import { CONFIG } from './config.js';
import { advance } from './logic.js';

export function defaultLayout() {
  const out = {};
  for (const [id, it] of Object.entries(CONFIG.items)) out[id] = { ...it.defaultPos };
  return out;
}

export function createState() {
  const S = CONFIG.start;
  return {
    v: 1,
    balance: S.balance,
    buffer: S.buffer,
    satiety: S.satiety,
    attempts: S.attempts,
    attemptProgress: 0,
    levels: { ...S.levels },
    layout: defaultLayout(),
    room: 'coder',              // открытая комната
    rigs: {},                   // фермы, поставленные в слоты {комната:{слот:1}}
    stored: {},                 // склад {комната:{вещь:1}}
    places: {},                 // расстановка {комната:{вещь:{u,v,flip}}}, метры по полу
    pendingReward: 0,           // награда мини-игры, ещё не забранная
    lastTs: Date.now(),         // момент последнего пересчёта (для офлайн-прогресса)
  };
}

/** Проверка расстановки: внутри комнаты и без пересечений. */
export function layoutValid(layout) {
  const N = CONFIG.room.size, rects = [];
  for (const [id, it] of Object.entries(CONFIG.items)) {
    const p = layout[id];
    if (!p) return false;
    const odd = p.rot % 2 === 1;
    const w = odd ? it.size.d : it.size.w, d = odd ? it.size.w : it.size.d;
    if (p.x < 0 || p.y < 0 || p.x + w > N || p.y + d > N) return false;
    for (const r of rects) if (p.x < r.x + r.w && r.x < p.x + w && p.y < r.y + r.d && r.y < p.y + d) return false;
    rects.push({ x: p.x, y: p.y, w, d });
  }
  return true;
}

export function loadState() {
  const base = createState();
  try {
    const raw = localStorage.getItem(CONFIG.saveKey);
    if (!raw) return base;
    const s = JSON.parse(raw);
    const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
    base.balance = num(s.balance, base.balance);
    base.buffer = num(s.buffer, base.buffer);
    base.satiety = Math.min(100, Math.max(0, num(s.satiety, base.satiety)));
    base.attempts = Math.max(0, Math.floor(num(s.attempts, base.attempts)));
    base.attemptProgress = Math.min(0.999, Math.max(0, num(s.attemptProgress, 0)));
    base.pendingReward = Math.max(0, num(s.pendingReward, 0));
    base.lastTs = num(s.lastTs, Date.now());
    for (const id of Object.keys(CONFIG.items)) {
      const lv = s.levels && s.levels[id];
      if (Number.isInteger(lv)) base.levels[id] = Math.min(CONFIG.items[id].maxLevel, Math.max(1, lv));
      const p = s.layout && s.layout[id];
      if (p && Number.isInteger(p.x) && Number.isInteger(p.y) && Number.isInteger(p.rot)) {
        base.layout[id] = { x: p.x, y: p.y, rot: ((p.rot % 4) + 4) % 4 };
      }
    }
    if (!layoutValid(base.layout)) base.layout = defaultLayout();
    if (typeof s.room === 'string') base.room = s.room;
    if (s.rigs && typeof s.rigs === 'object') for (const [room, all] of Object.entries(s.rigs)) if (all && typeof all === 'object') base.rigs[room] = Object.fromEntries(Object.keys(all).filter(k => all[k]).map(k => [k, 1]));
    if (s.stored && typeof s.stored === 'object') for (const [room, all] of Object.entries(s.stored)) if (all && typeof all === 'object') base.stored[room] = Object.fromEntries(Object.keys(all).filter(k => all[k]).map(k => [k, 1]));
    if (s.places && typeof s.places === 'object') for (const [room, all] of Object.entries(s.places)) {
      if (!all || typeof all !== 'object') continue;
      base.places[room] = {};
      for (const [key, o] of Object.entries(all)) if (o && Number.isFinite(o.u) && Number.isFinite(o.v)) base.places[room][key] = { u: Math.min(4, Math.max(0, o.u)), v: Math.min(4, Math.max(0, o.v)), flip: o.flip ? 1 : 0 };
    }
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
  const before = { balance: s.balance, buffer: s.buffer, attempts: s.attempts, satiety: s.satiety };
  advance(s, dt);
  return { dt, before };
}

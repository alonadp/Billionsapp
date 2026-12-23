// Игровая логика без UI: доход, пересчёт времени, действия.
import { CONFIG } from './config.js';

/** Сколько ферм докуплено в слоты во всех комнатах. */
export const rigCount = s => Object.values(s.rigs || {}).reduce((n, r) => n + Object.keys(r).length, 0);
export const slotCost = s => Math.round(CONFIG.slots.base * Math.pow(CONFIG.slots.growth, rigCount(s)));

export function derive(s) {
  const boost = 1 + CONFIG.slots.boost * rigCount(s), incomePerHour = CONFIG.income.perHour * boost;
  return { boost, incomePerHour, incomePerSec: incomePerHour / 3600, bufferCap: Math.round(CONFIG.income.buffer * boost) };
}

/** Продвинуть игровое время на dt секунд (и онлайн-тик, и офлайн-возврат). */
export function advance(s, dt) {
  if (!(dt > 0)) return;
  const d = derive(s);
  s.buffer = Math.min(d.bufferCap, s.buffer + d.incomePerSec * Math.min(dt, CONFIG.maxOfflineSec));
}

// ---------------- Действия (возвращают {ok, msg}) ----------------
export function collect(s) {
  const n = Math.floor(s.buffer);
  if (n < 1) return { ok: false, msg: 'Буфер пуст' };
  s.buffer -= n;
  s.balance += n;
  return { ok: true, msg: `+${n} ◎ на баланс`, amount: n };
}

/** Поставить ферму в пустой слот. */
export function installRig(s, room, key) {
  const all = s.rigs[room] || (s.rigs[room] = {}), cost = slotCost(s);
  if (all[key]) return { ok: false, msg: 'Слот уже занят' };
  if (s.balance < cost) return { ok: false, msg: `Не хватает ${cost - Math.floor(s.balance)} ◎` };
  s.balance -= cost; all[key] = 1;
  return { ok: true, msg: 'Ферма установлена' };
}

export function giveCoins(s, n) { s.balance += n; }

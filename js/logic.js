// Игровая логика без UI: вычисляемые параметры, пересчёт времени, действия.
import { CONFIG } from './config.js';

const I = CONFIG.items;

/** Сколько ферм докуплено в слоты во всех комнатах. */
export const rigCount = s => Object.values(s.rigs || {}).reduce((n, r) => n + Object.keys(r).length, 0);
export const slotCost = s => Math.round(CONFIG.slots.base * Math.pow(CONFIG.slots.growth, rigCount(s)));

export function derive(s) {
  const L = s.levels;
  const boost = 1 + CONFIG.slots.boost * rigCount(s), incomePerHour = I.miner.incomePerHour(L.miner) * boost;
  const satietyHours = I.kitchen.satietyHours(L.kitchen);
  return {
    incomePerHour,
    incomePerSec: incomePerHour / 3600,
    bufferCap: Math.round(I.miner.bufferCap(L.miner) * boost), boost,
    cooldownSec: CONFIG.attempts.baseCooldownMin * 60 * I.bed.cooldownMult(L.bed),
    maxAttempts: CONFIG.attempts.baseMax + I.bed.extraAttempts(L.bed),
    satietyDrain: 100 / (satietyHours * 3600),          // % в секунду
    rewardMult: I.pc.rewardMult(L.pc),
  };
}

/** Продвинуть игровое время на dt секунд (и онлайн-тик, и офлайн-возврат). */
export function advance(s, dt) {
  if (!(dt > 0)) return;
  dt = Math.min(dt, CONFIG.maxOfflineSec);
  const d = derive(s);

  // Доход в буфер (до вместимости)
  s.buffer = Math.min(d.bufferCap, s.buffer + d.incomePerSec * dt);

  // Сытость падает линейно; считаем, сколько времени был сыт, а сколько голоден
  const fedSec = s.satiety > 0 ? Math.min(dt, s.satiety / d.satietyDrain) : 0;
  const starvedSec = dt - fedSec;
  s.satiety = Math.max(0, s.satiety - d.satietyDrain * dt);

  // Попытки (скорость зависит от сытости)
  if (s.attempts >= d.maxAttempts) {
    s.attempts = d.maxAttempts;
    s.attemptProgress = 0;
  } else {
    const gain = (fedSec + starvedSec * CONFIG.attempts.starvedSpeedMult) / d.cooldownSec;
    const p = s.attemptProgress + gain;
    const whole = Math.floor(p);
    if (whole >= d.maxAttempts - s.attempts) {
      s.attempts = d.maxAttempts;
      s.attemptProgress = 0;
    } else {
      s.attempts += whole;
      s.attemptProgress = p - whole;
    }
  }
}

export const isStarving = s => s.satiety <= 0;

/** Секунд до следующей попытки (null если запас полный). */
export function secToNextAttempt(s) {
  const d = derive(s);
  if (s.attempts >= d.maxAttempts) return null;
  const mult = isStarving(s) ? CONFIG.attempts.starvedSpeedMult : 1;
  return ((1 - s.attemptProgress) * d.cooldownSec) / mult;
}

export function secSatietyLeft(s) {
  return s.satiety / derive(s).satietyDrain;
}

export function upgradeCost(id, level) {
  const u = I[id].upgrade;
  return Math.round(u.base * Math.pow(u.growth, level - 1));
}

// ---------------- Действия (возвращают {ok, msg}) ----------------

export function collect(s) {
  const n = Math.floor(s.buffer);
  if (n < 1) return { ok: false, msg: 'Буфер пуст' };
  s.buffer -= n;
  s.balance += n;
  return { ok: true, msg: `+${n} ◎ на баланс`, amount: n };
}

export function upgrade(s, id) {
  const lvl = s.levels[id];
  if (lvl >= I[id].maxLevel) return { ok: false, msg: 'Максимальный уровень' };
  const cost = upgradeCost(id, lvl);
  if (s.balance < cost) return { ok: false, msg: `Не хватает ${cost - Math.floor(s.balance)} ◎` };
  s.balance -= cost;
  s.levels[id] = lvl + 1;
  advance(s, 0);
  return { ok: true, msg: `${I[id].name}: уровень ${lvl + 1}` };
}

/** Поставить ферму в пустой слот. */
export function installRig(s, room, key) {
  const all = s.rigs[room] || (s.rigs[room] = {}), cost = slotCost(s);
  if (all[key]) return { ok: false, msg: 'Слот уже занят' };
  if (s.balance < cost) return { ok: false, msg: `Не хватает ${cost - Math.floor(s.balance)} ◎` };
  s.balance -= cost; all[key] = 1;
  return { ok: true, msg: 'Ферма установлена' };
}

export function feed(s) {
  const K = I.kitchen, l = s.levels.kitchen;
  if (s.satiety >= 99.5) return { ok: false, msg: 'Персонаж уже сыт' };
  const cost = K.feedCost(l);
  if (s.balance < cost) return { ok: false, msg: `Нужно ${cost} ◎` };
  s.balance -= cost;
  s.satiety = Math.min(100, s.satiety + K.feedRestore(l));
  const d = derive(s);
  if (s.attempts < d.maxAttempts) s.attemptProgress = Math.min(0.99, s.attemptProgress + K.feedBonus(l));
  return { ok: true, msg: `Покормлен: ${K.qualityName(l)}` };
}

export function spendAttempt(s) {
  if (s.attempts < 1) return false;
  s.attempts -= 1;
  return true;
}

export function giveCoins(s, n) { s.balance += n; }

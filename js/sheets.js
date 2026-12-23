// Окна действий для предметов. Каждое окно строится один раз, update() только обновляет значения.
import { CONFIG } from './config.js';
import * as L from './logic.js';
import { h, fmt, fmt1, fmtTime, fmtHours, toast, haptic, openSheet, statRow, barEl } from './ui.js';

const I = CONFIG.items;

/** Универсальный блок: уровень + таблица «сейчас → дальше» + кнопка улучшения. */
function upgradeBlock(ctx, id, rows) {
  const { state, changed } = ctx;
  const rowEls = rows.map(r => ({ ...r, ...statRow(r.label) }));
  const lvl = h('div', { class: 'lvl' });
  const btn = h('button', { class: 'btn primary', onclick: () => {
    const r = L.upgrade(state, id);
    toast(r.msg, r.ok ? 'ok' : 'bad'); haptic(r.ok ? 'success' : 'error');
    changed();
  } });
  const el = h('div', { class: 'block' }, lvl, ...rowEls.map(r => r.row), btn);
  const update = () => {
    const l = state.levels[id], max = I[id].maxLevel, isMax = l >= max;
    lvl.textContent = `Уровень ${l} / ${max}`;
    rowEls.forEach(r => r.set(isMax ? r.f(l) : `${r.f(l)} → ${r.f(l + 1)}`));
    if (isMax) { btn.textContent = 'Максимальный уровень'; btn.disabled = true; }
    else {
      const cost = L.upgradeCost(id, l);
      btn.textContent = `Улучшить · ${fmt(cost)} ◎`;
      btn.disabled = state.balance < cost;
    }
  };
  return { el, update };
}

function minerSheet(ctx, body) {
  const { state, changed } = ctx;
  const bar = barEl('gold'), txt = h('div', { class: 'big' });
  const collectBtn = h('button', { class: 'btn accent', onclick: () => {
    const r = L.collect(state); toast(r.msg, r.ok ? 'ok' : 'bad'); haptic(r.ok ? 'success' : 'error'); changed();
  } });
  const up = upgradeBlock(ctx, 'miner', [
    { label: 'Доход в буфер', f: l => `${fmt1(I.miner.incomePerHour(l) * L.derive(state).boost)} ◎/ч` },
    { label: 'Вместимость буфера', f: l => `${fmt(Math.round(I.miner.bufferCap(l) * L.derive(state).boost))} ◎` },
  ]);
  body.append(h('p', { class: 'desc' }, I.miner.desc), h('div', { class: 'block' }, txt, bar.el, collectBtn), up.el);
  return () => {
    const d = L.derive(state), n = Math.floor(state.buffer);
    txt.textContent = `Буфер: ${n} / ${d.bufferCap} ◎` + (state.buffer >= d.bufferCap ? ' · ПОЛОН' : '');
    bar.set(state.buffer / d.bufferCap);
    collectBtn.textContent = n >= 1 ? `Забрать +${n}` : 'Буфер пуст';
    collectBtn.disabled = n < 1;
    up.update();
  };
}

function bedSheet(ctx, body) {
  const { state } = ctx;
  const att = h('div', { class: 'big' }), tm = h('div', { class: 'sub' });
  const up = upgradeBlock(ctx, 'bed', [
    { label: 'Откат попытки', f: l => fmtHours(CONFIG.attempts.baseCooldownMin * I.bed.cooldownMult(l) / 60) },
    { label: 'Запас попыток', f: l => `${CONFIG.attempts.baseMax + I.bed.extraAttempts(l)}` },
  ]);
  body.append(h('p', { class: 'desc' }, I.bed.desc), h('div', { class: 'block' }, att, tm), up.el);
  return () => {
    const d = L.derive(state), next = L.secToNextAttempt(state);
    att.textContent = `Попытки: ${state.attempts} / ${d.maxAttempts}`;
    tm.textContent = next == null ? 'Запас полный' :
      `Следующая через ${fmtTime(next)}` + (L.isStarving(state) ? ' · голод −45%' : '');
    up.update();
  };
}

function kitchenSheet(ctx, body) {
  const { state, changed } = ctx, K = I.kitchen;
  const bar = barEl('food'), txt = h('div', { class: 'big' }), sub = h('div', { class: 'sub' });
  const info = h('div', { class: 'sub' });
  const feedBtn = h('button', { class: 'btn accent', onclick: () => {
    const r = L.feed(state); toast(r.msg, r.ok ? 'ok' : 'bad'); haptic(r.ok ? 'success' : 'error'); changed();
  } });
  const up = upgradeBlock(ctx, 'kitchen', [
    { label: 'Продукты', f: l => K.qualityName(l) },
    { label: 'Сытость держится', f: l => fmtHours(K.satietyHours(l)) },
    { label: 'Кормление восстанавливает', f: l => `+${K.feedRestore(l)}%` },
    { label: 'Цена кормления', f: l => `${K.feedCost(l)} ◎` },
    { label: 'Бонус (прогресс попытки)', f: l => `+${Math.round(K.feedBonus(l) * 100)}%` },
  ]);
  body.append(h('p', { class: 'desc' }, K.desc), h('div', { class: 'block' }, txt, bar.el, sub, feedBtn, info), up.el);
  return () => {
    const l = state.levels.kitchen;
    txt.textContent = `Сытость: ${Math.round(state.satiety)}%`;
    bar.set(state.satiety / 100);
    sub.textContent = L.isStarving(state)
      ? 'Голод: попытки восстанавливаются на 45% медленнее. Уровни не потеряны.'
      : `Хватит ещё на ${fmtTime(L.secSatietyLeft(state))}`;
    feedBtn.textContent = `Покормить · ${K.feedCost(l)} ◎`;
    feedBtn.disabled = state.balance < K.feedCost(l) || state.satiety >= 99.5;
    info.textContent = `${K.qualityName(l)}: +${K.feedRestore(l)}% сытости, +${Math.round(K.feedBonus(l) * 100)}% к прогрессу попытки`;
    up.update();
  };
}

function pcSheet(ctx, body) {
  const { state, startGame } = ctx;
  const att = h('div', { class: 'sub' });
  const up = upgradeBlock(ctx, 'pc', [{ label: 'Множитель наград', f: l => `×${fmt1(I.pc.rewardMult(l))}` }]);
  const cards = Object.entries(CONFIG.minigames).map(([gid, g]) => {
    const btn = h('button', { class: 'btn primary', onclick: () => startGame(gid) });
    const el = h('div', { class: 'card' },
      h('div', { class: 'card-h' }, h('span', { class: 'sheet-ico' }, g.icon), h('b', {}, g.title), h('span', { class: 'tag' }, `${g.duration} сек`)),
      h('p', {}, g.summary), h('p', { class: 'reward' }, g.rewardInfo), btn);
    return { btn, el };
  });
  body.append(h('div', { class: 'block' }, att), ...cards.map(c => c.el), up.el);
  return () => {
    const d = L.derive(state), next = L.secToNextAttempt(state);
    att.textContent = `Попытки: ${state.attempts} / ${d.maxAttempts}` + (next == null ? '' : ` · следующая через ${fmtTime(next)}`) +
      ` · награды ×${fmt1(d.rewardMult)}`;
    cards.forEach(c => {
      c.btn.disabled = state.attempts < 1;
      c.btn.textContent = state.attempts < 1 ? `Нет попыток · ${next == null ? '' : fmtTime(next)}` : 'Запустить · −1 попытка';
    });
    up.update();
  };
}

const BUILDERS = { miner: minerSheet, bed: bedSheet, kitchen: kitchenSheet, pc: pcSheet };

/** Пустой слот: поставить ещё одну ферму. */
export function openSlotSheet(ctx, room, key) {
  const { state } = ctx;
  openSheet({ title: `Слот ${room.slots.indexOf(key) + 1}`, icon: '', build: body => {
    const now = statRow('Доход сейчас'), then = statRow('Станет'), btn = h('button', { class: 'btn primary', onclick: () => {
      const r = L.installRig(state, room.name, key); toast(r.msg, r.ok ? 'ok' : 'bad'); haptic(r.ok ? 'success' : 'error');
      if (r.ok) { room.syncItems(); ctx.closeSheet(); } ctx.changed();
    } });
    body.append(h('p', { class: 'desc' }, 'Место под ферму. Каждая новая ферма прибавляет к доходу и вместимости буфера.'), h('div', { class: 'block' }, now.row, then.row, btn));
    return () => {
      const d = L.derive(state), base = d.incomePerHour / d.boost, cost = L.slotCost(state);
      now.set(`${fmt1(d.incomePerHour)} ◎/ч`); then.set(`${fmt1(base * (d.boost + CONFIG.slots.boost))} ◎/ч`);
      btn.textContent = state.balance < cost ? `Нужно ${fmt(cost)} ◎` : `Поставить ферму · ${fmt(cost)} ◎`; btn.disabled = state.balance < cost;
    };
  } });
}

/** Машина: сейчас старая, крутая откроется вместе с оплатой Stars. */
export function openCarSheet() {
  const card = (img, name, text, btn) => h('div', { class: 'card car' }, h('img', { src: `art/rooms/layers/${img}.webp`, alt: '' }), h('b', {}, name), h('p', {}, text), btn);
  openSheet({ title: 'Машина', icon: '', build: body => {
    body.append(card('car_old', 'Старая машина', 'Возит коробки, иногда заводится.', h('button', { class: 'btn', disabled: true }, 'Стоит в гараже')),
      card('car_sport', 'Спорткар «Искра»', 'Легендарная машина для твоего гаража.', h('button', { class: 'btn primary', disabled: true }, 'Скоро за Telegram Stars')));
  } });
}

export function openItemSheet(id, ctx) {
  const it = I[id];
  openSheet({ title: it.name, icon: it.icon, build: body => BUILDERS[id](ctx, body) });
}

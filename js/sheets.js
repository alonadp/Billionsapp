// Окна действий. Каждое окно строится один раз, update() только обновляет значения.
import { CONFIG } from './config.js';
import * as L from './logic.js';
import { h, fmt, fmt1, toast, haptic, openSheet, closeSheet, statRow, barEl } from './ui.js';

const BASE = 'art/rooms/';

function minerSheet(ctx, body) {
  const { state, changed } = ctx;
  const bar = barEl('gold'), txt = h('div', { class: 'big' }), rate = statRow('Доход'), rigs = statRow('Докуплено ферм');
  const btn = h('button', { class: 'btn accent', onclick: () => {
    const r = L.collect(state); toast(r.msg, r.ok ? 'ok' : 'bad'); haptic(r.ok ? 'success' : 'error'); changed();
  } });
  body.append(h('p', { class: 'desc' }, 'Фермы копят монеты в буфер, пока он не заполнится. Чтобы доход рос, ставьте новые фермы в пустые слоты.'),
    h('div', { class: 'block' }, txt, bar.el, btn), h('div', { class: 'block' }, rate.row, rigs.row));
  return () => {
    const d = L.derive(state), n = Math.floor(state.buffer);
    txt.textContent = `Буфер: ${n} / ${d.bufferCap} ◎` + (state.buffer >= d.bufferCap ? ' · ПОЛОН' : '');
    bar.set(state.buffer / d.bufferCap); btn.textContent = n >= 1 ? `Забрать +${n}` : 'Буфер пуст'; btn.disabled = n < 1;
    rate.set(`${fmt1(d.incomePerHour)} ◎/ч`); rigs.set(String(L.rigCount(state)));
  };
}

function pcSheet(ctx, body, room, key) {
  const cards = Object.entries(CONFIG.minigames).map(([gid, g]) => h('div', { class: 'card' },
    h('div', { class: 'card-h' }, h('b', {}, g.title), h('span', { class: 'tag' }, `${g.duration} сек`)),
    h('p', {}, g.summary), h('p', { class: 'reward' }, g.rewardInfo), h('button', { class: 'btn primary', onclick: () => ctx.startGame(gid) }, 'Играть')));
  if (room && room.kindOf(key)) body.append(h('button', { class: 'btn', onclick: () => openVariants(ctx, room, key) }, 'Сменить стол'));
  body.append(...cards);
}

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

// ---------------- Вид вещей и магазин ----------------
const RAR = { common: 'Обычная', rare: 'Редкая', legendary: 'Легендарная' };
const price = n => (n ? `⭐ ${n}` : 'Бесплатно');
const note = () => CONFIG.shop.free && h('p', { class: 'desc' }, 'Проверка: сейчас всё ставится бесплатно. Цены в звёздах примерные.');
/** Карточка варианта. tap() возвращает обещание: true, если получилось. */
function card(it, { on, tap }) {
  const el = h('button', { class: 'pick' + (on ? ' on' : ''), disabled: !on && !CONFIG.shop.free && it.stars > 0, onclick: async () => {
    if (el.classList.contains('busy')) return; el.classList.add('busy');
    try { await tap(); } catch (e) { toast('Не загрузилось, проверьте интернет', 'bad'); } el.classList.remove('busy');
  } }, h('img', { src: BASE + it.image, alt: '', loading: 'lazy' }), h('b', {}, it.name), h('span', { class: it.rarity || 'common' }, on ? 'Стоит сейчас' : price(it.stars)));
  if (it.rarity) el.title = RAR[it.rarity];
  return el;
}

/** Варианты стены или пола. */
export function openLooks(ctx, room, part) {
  openSheet({ title: part === 'wall' ? 'Стены' : 'Пол', icon: '', build: body => {
    const grid = h('div', { class: 'grid look ' + part }), draw = () => grid.replaceChildren(...room.data.looks[part].map(l => card(l, { on: room.look(part) === l.id, tap: async () => { await room.setLook(part, l.id); haptic('light'); ctx.changed(); draw(); } })));
    draw(); body.append(note() || '', grid);
  } });
}

/** Варианты одной вещи: диван на другой диван. */
export function openVariants(ctx, room, key) {
  const kind = room.kindOf(key); if (!kind) { toast(room.nameOf(key)); return; }
  openSheet({ title: room.data.kinds.find(k => k.id === kind).title, icon: '', build: body => {
    const grid = h('div', { class: 'grid' }), draw = () => grid.replaceChildren(...room.catalog(kind).map(it => card(it, { on: room.idOf(key) === it.id, tap: async () => {
      if (await room.setSkin(key, it.id)) { haptic('light'); ctx.changed(); draw(); } else toast('Не помещается: освободите место рядом', 'bad');
    } })));
    draw(); body.append(note() || '', grid, h('button', { class: 'btn', onclick: () => { room.putAway(key); closeSheet(); toast('Вещь на складе', 'ok'); } }, 'Убрать на склад'));
  } });
}

/** Магазин: добавить в комнату ещё одну вещь. */
export function openShop(ctx, room, first = 'sofa') {
  openSheet({ title: 'Магазин', icon: '', build: body => {
    const grid = h('div', { class: 'grid' }), tabs = h('div', { class: 'chips' }), kinds = room.data.kinds.filter(k => room.catalog(k.id).length);
    const show = id => {
      [...tabs.children].forEach((b, i) => b.classList.toggle('on', kinds[i].id === id));
      grid.replaceChildren(...room.catalog(id).map(it => card(it, { tap: async () => { if (await room.add(it.id)) { haptic('success'); toast(`${it.name}: в комнате`, 'ok'); ctx.changed(); } else { haptic('error'); toast('Нет свободного места. Уберите что-нибудь на склад.', 'bad'); } } })));
    };
    tabs.append(...kinds.map(k => h('button', { onclick: () => show(k.id) }, k.title))); show(first);
    body.append(note() || '', tabs, grid);
  } });
}

export function openItemSheet(id, ctx, room, key) {
  openSheet({ title: id === 'pc' ? 'Компьютер' : 'Фермы', icon: '', build: body => (id === 'pc' ? pcSheet(ctx, body, room, key) : minerSheet(ctx, body)) });
}

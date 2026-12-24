import { CONFIG } from './config.js';
import { loadState, saveState, resetSave, catchUp } from './state.js';
import * as L from './logic.js';
import { createRoom } from './roomfactory.js';
import { GAMES } from './minigames/index.js';
import { openMinigame } from './minigames/runner.js';
import { openItemSheet, openSlotSheet, openCarSheet, openLooks, openVariants, openShop } from './sheets.js';
import { $, h, fmt, fmtTime, toast, haptic, openSheet, closeSheet, updateSheet, sheetOpen } from './ui.js';

// ---- Telegram Mini App ----
const tg = window.Telegram && window.Telegram.WebApp;
if (tg) {
  try { tg.ready(); tg.expand(); tg.setHeaderColor && tg.setHeaderColor('#1b2836'); tg.setBackgroundColor && tg.setBackgroundColor('#1b2836'); tg.disableVerticalSwipes && tg.disableVerticalSwipes(); } catch (e) { /* ignore */ }
}
const DEBUG = new URLSearchParams(location.search).has('debug');

// ---- Состояние ----
const state = loadState();
let inGame = false;

function persist() { saveState(state); }

function tick() {
  const r = catchUp(state);
  if (r.dt >= CONFIG.offlineReportMinSec) reportOffline(r);
  renderHud();
  if (sheetOpen()) updateSheet();
}

function reportOffline({ dt, before }) {
  const got = Math.floor(state.buffer - before.buffer), parts = got > 0 ? [`+${got} ◎ в буфер`] : [];
  if (parts.length) toast(`Пока вас не было (${fmtTime(dt)}): ${parts.join(', ')}`, 'ok');
}

// ---- HUD ----
const el = id => document.getElementById(id);
function renderHud() {
  const d = L.derive(state);
  el('v-balance').textContent = fmt(state.balance);
  el('v-income').textContent = `+${fmt(d.incomePerHour)} ◎/ч`;
}

// ---- Предметы ----
const ctx = {
  state,
  changed() { persist(); renderHud(); updateSheet(); },
  startGame, closeSheet,
};

function bubble(id) {
  if (id === 'slot') { const c = L.slotCost(state); return { l1: `+ ${fmt(c)} ◎`, l2: ' ', hot: state.balance >= c }; }
  if (id === 'car') return { l1: 'Машина', l2: 'Сменить' };
  if (id === 'pc') return { l1: 'Компьютер', l2: 'Играть', hot: true };
  const d = L.derive(state), n = Math.floor(state.buffer);
  return { l1: 'Фермы', l2: n >= 1 ? `Забрать +${n}` : `+${fmt(d.incomePerHour)} ◎/ч`, hot: n >= d.bufferCap * 0.8 };
}

let room;
try { room = await createRoom($('#scene'), state, {
  onTap(id, key) {
    haptic('light');
    if (id === 'cat') toast('Мур-р-р'); else if (id === 'slot') openSlotSheet(ctx, room, key); else if (id === 'car') openCarSheet();
    else if (id === 'wall' || id === 'floor') openLooks(ctx, room, id); else if (id === 'item') openVariants(ctx, room, key); else openItemSheet(id, ctx, room, key);
  },
  onLoad(p) { el('load').hidden = p >= 1; el('load-bar').style.width = p * 100 + '%'; },
  bubble,
  onLayout() { persist(); updateArrangeButtons(); },
  onSelect() { updateArrangeButtons(); },
  onBlocked() { toast('Сюда нельзя: место занято', 'bad'); haptic('error'); },
}); } catch (e) { el('load-text').textContent = 'Не загрузилось. Закройте и откройте игру ещё раз.'; throw e; }

// ---- Режимы ----
const HINT = matchMedia('(pointer: fine)').matches ? 'Нажми на вещь, стену или пол. Колёсико приближает.' : 'Нажми на вещь, стену или пол. Двумя пальцами приближай.';
el('hint').textContent = HINT;
function setMode(m) {
  closeSheet();
  room.setMode(m);
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
  el('arrange-tools').hidden = m !== 'arrange'; el('places').hidden = m === 'arrange';
  el('hint').textContent = m === 'arrange'
    ? 'Перетащи вещь или картину на стене. Тап: выбрать.'
    : HINT;
  updateArrangeButtons();
}
function updateArrangeButtons() {
  const key = room && room.selected, n = room ? room.storage.length : 0;
  el('btn-rotate').disabled = !key || key[0] === '|'; el('btn-away').disabled = !key; el('btn-swap').disabled = !key || !room.kindOf(key);
  el('btn-store').textContent = n ? `Склад · ${n}` : 'Склад';
}
document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
el('btn-rotate').addEventListener('click', async () => {
  if (!await room.rotateSelected()) toast('Не удаётся повернуть — нет места', 'bad');
  else haptic('light');
});
el('btn-away').addEventListener('click', () => { if (room.putAway()) { haptic('light'); toast('Вещь на складе', 'ok'); } });
el('btn-store').addEventListener('click', openStorage);
el('btn-swap').addEventListener('click', () => openVariants(ctx, room, room.selected));
el('btn-shop').addEventListener('click', () => { haptic('light'); openShop(ctx, room); });
function openStorage() {
  openSheet({ title: 'Склад', icon: '', build: body => {
    const list = h('div', { class: 'store' }), clear = h('button', { class: 'btn', onclick: () => { room.clearRoom(); haptic('light'); draw(); } }, 'Очистить комнату');
    let sure = false;
    const back = h('button', { class: 'btn', onclick: async () => {
      if (!sure) { sure = true; back.textContent = 'Точно вернуть?'; return; }
      await room.resetLayout(); closeSheet(); toast('Комната как в начале', 'ok');
    } }, 'Вернуть как было');
    const draw = () => {
      const all = room.storage; clear.disabled = all.length === room.movable.length;
      list.replaceChildren(...(all.length ? all.map(it => {
        const pic = h('canvas', { width: 96, height: 96 }), k = Math.min(96 / it.img.width, 96 / it.img.height); pic.getContext('2d').drawImage(it.img, 48 - it.img.width * k / 2, 48 - it.img.height * k / 2, it.img.width * k, it.img.height * k);
        return h('div', { class: 'store-row' }, pic, h('span', {}, it.name),
          it.role && h('button', { class: 'btn', onclick: () => (it.role === 'car' ? openCarSheet() : openItemSheet(it.role, ctx, room, it.key)) }, 'Открыть'),
          h('button', { class: 'btn primary', onclick: () => { if (room.takeOut(it.key)) { haptic('light'); toast('Вещь снова в комнате', 'ok'); draw(); } else toast('Нет свободного места', 'bad'); } }, 'Поставить'));
      }) : [h('p', { class: 'desc' }, 'Склад пуст. Выберите вещь в комнате и нажмите «Убрать».')]));
    };
    draw(); body.append(h('div', { class: 'store-top' }, clear, back), list);
  } });
}

// ---- Комнаты ----
const tabs = el('rooms');
for (const r of room.rooms) tabs.append(h('button', { 'data-room': r.id, onclick: () => goRoom(r.id) }, r.title));
const markRoom = id => tabs.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.room === id));
async function goRoom(id) {
  if (id === room.name) return;
  haptic('light'); closeSheet(); markRoom(id);
  try { await room.setRoom(id); } catch (e) { el('load').hidden = true; toast('Комната не загрузилась, проверьте интернет', 'bad'); }
  markRoom(room.name);
}
markRoom(room.name);

// ---- Мини-игры ----
function startGame(gid) {
  const def = CONFIG.minigames[gid];
  closeSheet(); inGame = true; room.setActive(false); persist(); renderHud();
  openMinigame({
    def, factory: GAMES[gid], rewardMult: 1,
    onEnd(coins) { state.pendingReward = coins; persist(); },
    onClaim(coins) { claim(coins); },
  });
}
function claim(coins) {
  L.giveCoins(state, coins); state.pendingReward = 0; inGame = false; room.setActive(true);
  persist(); renderHud(); toast(`+${fmt(coins)} ◎ получено`, 'ok');
}
function offerPending() {
  if (state.pendingReward <= 0) return;
  const n = state.pendingReward;
  openSheet({ title: 'Незабранная награда', icon: '', build: body => {
    body.append(h('p', { class: 'desc' }, 'Прошлый раунд завершился, но награда не была забрана.'),
      h('button', { class: 'btn accent', onclick: () => { claim(n); closeSheet(); } }, `Забрать +${fmt(n)} ◎`));
  } });
}

// ---- Меню ----
el('btn-menu').addEventListener('click', () => openSheet({ title: 'Меню', icon: '', build: body => {
  body.append(h('p', { class: 'desc' }, 'Прогресс сохраняется автоматически. Время идёт и пока вы не в игре.'),
    h('button', { class: 'btn', onclick: () => { if (confirm('Стереть весь прогресс?')) { resetSave(); location.reload(); } } }, 'Сбросить прогресс'));
  if (DEBUG) {
    body.append(
      h('button', { class: 'btn', onclick: () => { state.balance += 1000; ctx.changed(); } }, '+1000 ◎'),
      h('button', { class: 'btn', onclick: () => { state.lastTs -= 3600e3; tick(); } }, 'Перемотать +1 час'));
  }
} }));

// ---- Запуск ----
const first = catchUp(state);
if (first.dt >= CONFIG.offlineReportMinSec) reportOffline(first);
renderHud(); persist();
setInterval(tick, CONFIG.tickMs);
setInterval(persist, CONFIG.autosaveMs);
document.addEventListener('visibilitychange', () => { if (!document.hidden) tick(); else { persist(); } });
window.addEventListener('pagehide', () => { catchUp(state); persist(); });
offerPending();
if (DEBUG) window.__game = { state, room, L, tick, claim };

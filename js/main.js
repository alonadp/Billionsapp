import { CONFIG } from './config.js';
import { loadState, saveState, resetSave, catchUp } from './state.js';
import * as L from './logic.js';
import { createRoom } from './roomfactory.js';
import { GAMES } from './minigames/index.js';
import { openMinigame } from './minigames/runner.js';
import { openItemSheet, openSlotSheet, openCarSheet } from './sheets.js';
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
  const gainedBuf = Math.floor(state.buffer - before.buffer);
  const gainedAtt = state.attempts - before.attempts;
  const parts = [];
  if (gainedBuf > 0) parts.push(`+${gainedBuf} ◎ в буфер`);
  if (gainedAtt > 0) parts.push(`+${gainedAtt} поп.`);
  if (before.satiety > 0 && state.satiety <= 0) parts.push('персонаж проголодался');
  if (parts.length) toast(`Пока вас не было (${fmtTime(dt)}): ${parts.join(', ')}`, 'ok');
}

// ---- HUD ----
const el = id => document.getElementById(id);
function renderHud() {
  const d = L.derive(state), next = L.secToNextAttempt(state);
  el('v-balance').textContent = fmt(state.balance);
  el('v-attempts').textContent = `${state.attempts}/${d.maxAttempts}`;
  el('pips').innerHTML = Array.from({ length: d.maxAttempts }, (_, i) => `<i class="${i < state.attempts ? 'on' : ''}"></i>`).join('');
  el('v-timer').textContent = next == null ? 'MAX' : fmtTime(next);
  el('v-sat').textContent = Math.round(state.satiety) + '%';
  el('b-sat').style.width = state.satiety + '%';
  el('chip-sat').classList.toggle('low', state.satiety < 30);
  el('warn').hidden = !L.isStarving(state) || inGame;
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
  const l = state.levels[id], it = CONFIG.items[id], maxed = l >= it.maxLevel;
  const canUp = !maxed && state.balance >= L.upgradeCost(id, l);
  const l1 = maxed ? `Ур. ${l} · MAX` : canUp ? `Ур. ${l} ↑` : `Ур. ${l}`;
  let l2 = 'ТАП', hot = false;
  if (id === 'miner') { const n = Math.floor(state.buffer); l2 = n >= 1 ? `Забрать +${n}` : `+${Math.round(L.derive(state).incomePerHour)} монет/час`; hot = hot || n >= Math.max(1, L.derive(state).bufferCap * 0.8); }
  if (id === 'bed') l2 = 'Отдых';
  if (id === 'kitchen') { l2 = `Сытость ${Math.round(state.satiety)}%`; hot = hot || state.satiety < 30; }
  if (id === 'pc') { l2 = state.attempts > 0 ? `Играть ${state.attempts}/${L.derive(state).maxAttempts}` : 'Нет попыток'; hot = hot || state.attempts > 0; }
  return { l1, l2, hot };
}

let room;
try { room = await createRoom($('#scene'), state, {
  onTap(id, key) { haptic('light'); if (id === 'cat') toast('Мур-р-р'); else if (id === 'slot') openSlotSheet(ctx, room, key); else if (id === 'car') openCarSheet(); else openItemSheet(id, ctx); },
  onLoad(p) { el('load').hidden = p >= 1; el('load-bar').style.width = p * 100 + '%'; },
  bubble,
  onLayout() { persist(); updateArrangeButtons(); },
  onSelect() { updateArrangeButtons(); },
  onBlocked() { toast('Сюда нельзя: место занято', 'bad'); haptic('error'); },
}); } catch (e) { el('load-text').textContent = 'Не загрузилось. Закройте и откройте игру ещё раз.'; throw e; }

// ---- Режимы ----
function setMode(m) {
  closeSheet();
  room.setMode(m);
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
  el('arrange-tools').hidden = m !== 'arrange'; el('rooms').hidden = m === 'arrange';
  el('hint').textContent = m === 'arrange'
    ? 'Перетащи предмет, чтобы переставить. Тап: выбрать вещь.'
    : 'Тапни по предмету. Свайпом двигай камеру.';
  updateArrangeButtons();
}
function updateArrangeButtons() {
  const key = room && room.selected, n = room ? room.storage.length : 0;
  el('btn-rotate').disabled = !key || key[0] === '|'; el('btn-away').disabled = !key;
  el('btn-store').textContent = n ? `Склад · ${n}` : 'Склад';
}
document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
el('btn-rotate').addEventListener('click', () => {
  if (!room.rotateSelected()) toast('Не удаётся повернуть — нет места', 'bad');
  else haptic('light');
});
el('btn-away').addEventListener('click', () => { if (room.putAway()) { haptic('light'); toast('Вещь на складе', 'ok'); } });
el('btn-store').addEventListener('click', openStorage);
function openStorage() {
  openSheet({ title: 'Склад', icon: '', build: body => {
    const list = h('div', { class: 'store' }), clear = h('button', { class: 'btn', onclick: () => { room.clearRoom(); haptic('light'); draw(); } }, 'Очистить комнату');
    let sure = false;
    const back = h('button', { class: 'btn', onclick: () => {
      if (!sure) { sure = true; back.textContent = 'Точно вернуть?'; return; }
      room.resetLayout(); closeSheet(); toast('Комната как в начале', 'ok');
    } }, 'Вернуть как было');
    const draw = () => {
      const all = room.storage; clear.disabled = all.length === room.movable.length;
      list.replaceChildren(...(all.length ? all.map(it => {
        const pic = h('canvas', { width: 96, height: 96 }), k = Math.min(96 / it.img.width, 96 / it.img.height); pic.getContext('2d').drawImage(it.img, 48 - it.img.width * k / 2, 48 - it.img.height * k / 2, it.img.width * k, it.img.height * k);
        return h('div', { class: 'store-row' }, pic, h('span', {}, it.name),
          it.role && h('button', { class: 'btn', onclick: () => (it.role === 'car' ? openCarSheet() : openItemSheet(it.role, ctx)) }, 'Открыть'),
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
  if (!L.spendAttempt(state)) { toast('Нет попыток', 'bad'); return; }
  const def = CONFIG.minigames[gid];
  closeSheet(); inGame = true; room.setActive(false); persist(); renderHud();
  openMinigame({
    def, factory: GAMES[gid], rewardMult: L.derive(state).rewardMult,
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
      h('button', { class: 'btn', onclick: () => { state.attempts = L.derive(state).maxAttempts; ctx.changed(); } }, 'Полные попытки'),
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

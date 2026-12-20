import { CONFIG } from './config.js';
import { loadState, saveState, resetSave, catchUp, defaultLayout } from './state.js';
import * as L from './logic.js';
import { createRoom } from './roomfactory.js';
import { GAMES } from './minigames/index.js';
import { openMinigame } from './minigames/runner.js';
import { openItemSheet } from './sheets.js';
import { $, h, fmt, fmtTime, toast, haptic, openSheet, closeSheet, updateSheet, sheetOpen } from './ui.js';

// ---- Telegram Mini App ----
const tg = window.Telegram && window.Telegram.WebApp;
if (tg) {
  try { tg.ready(); tg.expand(); tg.setHeaderColor && tg.setHeaderColor('#0b1220'); tg.setBackgroundColor && tg.setBackgroundColor('#0b1220'); tg.disableVerticalSwipes && tg.disableVerticalSwipes(); } catch (e) { /* ignore */ }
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
  startGame,
};

function bubble(id) {
  const l = state.levels[id], it = CONFIG.items[id], maxed = l >= it.maxLevel;
  const canUp = !maxed && state.balance >= L.upgradeCost(id, l);
  const l1 = maxed ? `Ур. ${l} · MAX` : canUp ? `Ур. ${l} → ${l + 1}` : `Ур. ${l}`;
  let l2 = 'ТАП', hot = canUp;
  if (id === 'miner') { const n = Math.floor(state.buffer); l2 = n >= 1 ? `забрать +${n}` : 'буфер пуст'; hot = hot || n >= Math.max(1, L.derive(state).bufferCap * 0.8); }
  if (id === 'bed') { const d = L.derive(state); l2 = `попытки ${state.attempts}/${d.maxAttempts}`; }
  if (id === 'kitchen') { l2 = `сытость ${Math.round(state.satiety)}%`; hot = hot || state.satiety < 30; }
  if (id === 'pc') { l2 = state.attempts > 0 ? `играть · ${state.attempts}/${L.derive(state).maxAttempts}` : 'нет попыток'; hot = hot || state.attempts > 0; }
  return { l1, l2, hot };
}

const room = await createRoom($('#scene'), state, {
  onTap(id) { haptic('light'); openItemSheet(id, ctx); },
  bubble,
  onLayout() { persist(); updateArrangeButtons(); },
  onSelect() { updateArrangeButtons(); },
  onBlocked() { toast('Сюда нельзя', 'bad'); haptic('error'); },
});

// ---- Режимы ----
function setMode(m) {
  closeSheet();
  room.setMode(m);
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
  el('arrange-tools').hidden = m !== 'arrange';
  el('hint').textContent = m === 'arrange'
    ? 'Перетащи предмет, чтобы переставить. Тап — выбрать, затем «Повернуть».'
    : 'Тапни по предмету. Свайпом двигай камеру.';
  updateArrangeButtons();
}
function updateArrangeButtons() { el('btn-rotate').disabled = !room.selected; }
document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
el('btn-rotate').addEventListener('click', () => {
  if (!room.rotateSelected()) toast('Не удаётся повернуть — нет места', 'bad');
  else haptic('light');
});
el('btn-reset-layout').addEventListener('click', () => {
  state.layout = defaultLayout(); state.layers = {}; room.selected = null; room.syncItems(); persist(); updateArrangeButtons(); toast('Расстановка сброшена');
});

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

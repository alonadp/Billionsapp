// Мелкие UI-хелперы: DOM-билдер, форматирование, тосты, шторка (bottom sheet).
export const $ = (s, r = document) => r.querySelector(s);

export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === 'class') el.className = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat()) {
    if (kid == null || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(kid));
  }
  return el;
}

export function fmt(n) {
  n = Math.floor(n);
  if (n >= 1e9) return (n / 1e9).toFixed(1) + 'B';
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
  if (n >= 1e4) return (n / 1e3).toFixed(1) + 'K';
  return String(n);
}
export const fmt1 = n => (Math.round(n * 10) / 10).toString();

export function fmtTime(sec) {
  sec = Math.max(0, Math.ceil(sec));
  const hh = Math.floor(sec / 3600), mm = Math.floor((sec % 3600) / 60), ss = sec % 60;
  const p = n => String(n).padStart(2, '0');
  return hh ? `${hh}:${p(mm)}:${p(ss)}` : `${p(mm)}:${p(ss)}`;
}
export function fmtHours(hours) {
  return hours >= 1 ? `${fmt1(hours)} ч` : `${Math.round(hours * 60)} мин`;
}

export function haptic(kind = 'light') {
  try {
    const hf = window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.HapticFeedback;
    if (!hf) return;
    if (kind === 'success' || kind === 'error' || kind === 'warning') hf.notificationOccurred(kind);
    else hf.impactOccurred(kind);
  } catch (e) { /* ignore */ }
}

let toastTimer;
export function toast(msg, kind = '') {
  const el = $('#toast');
  el.textContent = msg; el.className = 'show ' + kind;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.className = ''), 2200);
}

// ---------------- Шторка ----------------
let active = null;

export function closeSheet() {
  if (!active) return;
  active.root.remove();
  active = null;
}
/** build(body) строит DOM один раз и возвращает update() — лёгкое обновление текстов. */
export function openSheet({ title, icon, build }) {
  closeSheet();
  const body = h('div', { class: 'sheet-body' });
  const root = h('div', { class: 'backdrop', onpointerdown: e => { if (e.target === root) closeSheet(); } },
    h('div', { class: 'sheet' },
      h('div', { class: 'sheet-head' },
        h('span', { class: 'sheet-ico' }, icon), h('h2', {}, title),
        h('button', { class: 'x', onclick: closeSheet, 'aria-label': 'Закрыть' }, '✕')),
      body));
  $('#sheet-root').append(root);
  active = { root, update: build(body) || (() => {}) };
  active.update();
}
export const updateSheet = () => active && active.update();
export const sheetOpen = () => !!active;

// Строка «характеристика: текущее → следующее»
export function statRow(label) {
  const v = h('b'); const row = h('div', { class: 'row' }, h('span', {}, label), v);
  return { row, set: txt => { v.textContent = txt; } };
}
export function barEl(cls = '') {
  const i = h('i'); return { el: h('div', { class: 'bar ' + cls }, i), set: p => { i.style.width = Math.max(0, Math.min(100, p * 100)) + '%'; } };
}

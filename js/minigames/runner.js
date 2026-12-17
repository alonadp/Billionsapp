// Общая оболочка мини-игры: таймер, счёт, обратный отсчёт, экран результата и «Забрать награду».
// Игра = фабрика factory(env) -> { mount(body), update(dt, timeLeft), result(), destroy?() }
import { h, fmt, haptic } from '../ui.js';

export function openMinigame({ def, factory, rewardMult, onEnd, onClaim }) {
  const root = document.getElementById('game-root');
  root.replaceChildren(); root.classList.add('open');

  const timers = new Set();
  let left = def.duration, ended = false, running = false, raf = 0, last = 0;

  const scoreEl = h('b', {}, '0');
  const timeEl = h('b', {}, String(left));
  const bar = h('i');
  const body = h('div', { class: 'mg-body' });
  const overlay = h('div', { class: 'mg-overlay' });
  const shell = h('div', { class: 'mg' },
    h('div', { class: 'mg-head' },
      h('span', { class: 'sheet-ico' }, def.icon), h('h2', {}, def.title),
      h('button', { class: 'mg-x', onclick: () => end() }, 'Завершить')),
    h('div', { class: 'mg-stats' },
      h('div', {}, 'Время ', timeEl, ' с'), h('div', { class: 'bar gold' }, bar), h('div', {}, 'Очки ', scoreEl)),
    body, overlay);
  root.append(shell);

  const env = {
    cfg: def.params, body,
    get timeLeft() { return left; },
    setScore(n) { scoreEl.textContent = String(Math.round(n)); },
    addTime(d) { left = Math.max(0, left + d); },
    finish() { end(); },
    after(ms, fn) { const id = setTimeout(() => { timers.delete(id); if (!ended) fn(); }, ms); timers.add(id); return id; },
  };
  const game = factory(env);
  game.mount(body);
  if (new URLSearchParams(location.search).has('debug')) window.__mg = game;

  function frame(ts) {
    if (ended) return;
    const dt = Math.min(0.05, (ts - last) / 1000); last = ts;
    left = Math.max(0, left - dt);
    timeEl.textContent = String(Math.ceil(left));
    bar.style.width = (left / def.duration) * 100 + '%';
    game.update(dt, left);
    if (left <= 0) return end();
    raf = requestAnimationFrame(frame);
  }
  function start() {
    overlay.className = 'mg-overlay'; overlay.replaceChildren();
    running = true; last = performance.now(); raf = requestAnimationFrame(frame);
  }
  function end() {
    if (ended) return;
    ended = true; cancelAnimationFrame(raf);
    timers.forEach(clearTimeout); timers.clear();
    if (game.destroy) game.destroy();
    const r = game.result();
    const coins = Math.max(0, Math.round(r.coins * rewardMult));
    onEnd(coins);                       // сохранить «не забранную» награду
    haptic('success');
    overlay.className = 'mg-overlay show result';
    overlay.replaceChildren(h('div', { class: 'res' },
      h('h3', {}, 'Раунд завершён'),
      h('div', { class: 'res-score' }, `${Math.round(r.score)}`, h('small', {}, ' очков')),
      h('div', { class: 'res-rows' }, ...r.rows.map(([k, v]) => h('div', { class: 'row' }, h('span', {}, k), h('b', {}, String(v))))),
      h('div', { class: 'res-reward' }, `Награда: +${fmt(coins)} 🪙`,
        rewardMult > 1 ? h('small', {}, ` (бонус ПК ×${rewardMult.toFixed(1)})`) : null),
      h('button', { class: 'btn accent', onclick: () => { onClaim(coins); root.classList.remove('open'); root.replaceChildren(); } }, 'Забрать награду')));
  }

  // обратный отсчёт 3-2-1
  overlay.className = 'mg-overlay show';
  let n = 3;
  const tick = () => {
    if (n === 0) return start();
    overlay.replaceChildren(h('div', { class: 'count' }, String(n)));
    n--; env.after(700, tick);
  };
  tick();
  return { end };
}

export const rand = (a, b) => a + Math.random() * (b - a);
export const randInt = (a, b) => Math.floor(rand(a, b + 1));
export const pick = arr => arr[Math.floor(Math.random() * arr.length)];
export const shuffle = arr => { for (let i = arr.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [arr[i], arr[j]] = [arr[j], arr[i]]; } return arr; };

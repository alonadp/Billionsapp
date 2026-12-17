// «Взлом порта» — сетка с поворачиваемыми сегментами, реальная проверка связности Вход → Выход.
import { h } from '../ui.js';
import { randInt, pick, shuffle } from './runner.js';

const DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0]; // N E S W
const BASE = { straight: [0, 2], corner: [0, 1] };
const openings = (type, rot) => BASE[type].map(d => (d + rot) % 4);

/** Случайный простой путь от (0,r0) до (n-1,r1) длиной >= minLen. */
function genPath(n, minLen) {
  for (let attempt = 0; attempt < 300; attempt++) {
    const r0 = randInt(0, n - 1), r1 = randInt(0, n - 1);
    const path = [[0, r0]], seen = new Set([r0 * n]);
    let budget = 4000;
    const dfs = (x, y) => {
      if (--budget < 0) return false;
      if (x === n - 1 && y === r1) return path.length >= minLen;
      for (const d of shuffle([0, 1, 2, 3])) {
        const nx = x + DX[d], ny = y + DY[d];
        if (nx < 0 || ny < 0 || nx >= n || ny >= n || seen.has(ny * n + nx)) continue;
        seen.add(ny * n + nx); path.push([nx, ny]);
        if (dfs(nx, ny)) return true;
        path.pop(); seen.delete(ny * n + nx);
      }
      return false;
    };
    if (dfs(0, r0)) return { path, r0, r1 };
  }
  // запасной вариант: прямая линия
  const path = Array.from({ length: n }, (_, i) => [i, 0]);
  return { path, r0: 0, r1: 0 };
}

export default function port(env) {
  const c = env.cfg, n = c.grid;
  let grid = [], r0, r1, pathLen, minMoves = 0, moves = 0, solved = false, progress = 0, timeLeftAtSolve = 0;
  let cellEls = [], wrap;

  function build() {
    const g = genPath(n, c.minPath); r0 = g.r0; r1 = g.r1; pathLen = g.path.length;
    grid = Array.from({ length: n }, () => Array(n).fill(null));
    g.path.forEach(([x, y], i) => {
      const dIn = i === 0 ? 3 : DX.findIndex((_, d) => x + DX[d] === g.path[i - 1][0] && y + DY[d] === g.path[i - 1][1]);
      const dOut = i === g.path.length - 1 ? 1 : DX.findIndex((_, d) => x + DX[d] === g.path[i + 1][0] && y + DY[d] === g.path[i + 1][1]);
      const type = Math.abs(dIn - dOut) === 2 ? 'straight' : 'corner';
      let solvedRot = 0;
      for (let r = 0; r < 4; r++) { const o = openings(type, r); if (o.includes(dIn) && o.includes(dOut)) { solvedRot = r; break; } }
      const mod = type === 'straight' ? 2 : 4;
      const off = type === 'straight' ? 1 : randInt(1, 3);
      const rot = (solvedRot + off) % 4;
      minMoves += (solvedRot - rot + 4) % mod;
      grid[y][x] = { type, rot, deg: rot * 90, onPath: true, solvedRot };
    });
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      if (grid[y][x]) continue;
      if (Math.random() < c.wallChance) grid[y][x] = { type: 'wall' };
      else { const rot = randInt(0, 3); grid[y][x] = { type: pick(['straight', 'corner']), rot, deg: rot * 90 }; }
    }
  }

  /** Идём по цепочке от входа; каждая клетка имеет ровно 2 отверстия. */
  function trace() {
    const chain = [];
    let x = 0, y = r0, came = 3;               // «пришли» с запада (вход)
    const seen = new Set();
    while (x >= 0 && y >= 0 && x < n && y < n) {
      const cell = grid[y][x];
      if (cell.type === 'wall' || seen.has(y * n + x)) break;
      const o = openings(cell.type, cell.rot);
      if (!o.includes(came)) break;
      seen.add(y * n + x); chain.push([x, y]);
      const out = o.find(d => d !== came);
      if (x === n - 1 && y === r1 && out === 1) return { chain, solved: true };
      x += DX[out]; y += DY[out]; came = (out + 2) % 4;
    }
    return { chain, solved: false };
  }

  function refresh() {
    const { chain, solved: ok } = trace();
    const lit = new Set(chain.map(([x, y]) => y * n + x));
    cellEls.forEach(({ el, x, y }) => el.classList.toggle('lit', lit.has(y * n + x)));
    progress = ok ? 1 : Math.min(0.99, chain.length / pathLen);
    env.setScore(progress * 100);
    if (ok && !solved) {
      solved = true; timeLeftAtSolve = env.timeLeft;
      wrap.classList.add('solved');
      env.after(700, () => env.finish());
    }
  }

  const svg = type => type === 'straight'
    ? '<svg viewBox="0 0 100 100"><line x1="50" y1="0" x2="50" y2="100"/></svg>'
    : '<svg viewBox="0 0 100 100"><path d="M50 0 L50 50 L100 50"/></svg>';

  return {
    mount(body) {
      build();
      wrap = h('div', { class: 'pt-wrap' });
      const gridEl = h('div', { class: 'pt-grid', style: `--n:${n}` });
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const cell = grid[y][x];
        const el = h('div', { class: 'pt-cell ' + cell.type, html: cell.type === 'wall' ? '' : svg(cell.type) });
        if (cell.type !== 'wall') {
          el.style.transform = `rotate(${cell.deg}deg)`;
          el.addEventListener('pointerdown', ev => {
            ev.preventDefault(); if (solved) return;
            cell.rot = (cell.rot + 1) % 4; cell.deg += 90; moves++;
            el.style.transform = `rotate(${cell.deg}deg)`;
            refresh();
          });
        }
        cellEls.push({ el, x, y }); gridEl.append(el);
      }
      const mk = (cls, txt, row) => { const m = h('div', { class: 'pt-mark ' + cls }, txt); m.style.top = ((row + 0.5) / n) * 100 + '%'; return m; };
      wrap.append(gridEl, mk('in', 'ВХОД ▶', r0), mk('out', '▶ ВЫХОД', r1));
      body.append(h('div', { class: 'pt-box' }, wrap, h('p', { class: 'hint' }, 'Тап по клетке — поворот на 90°. Соедини ВХОД с ВЫХОДОМ.')));
      refresh();
    },
    update() {},
    result() {
      const eff = moves ? Math.min(1, minMoves / moves) : 0;
      let coins, rows;
      if (solved) {
        coins = c.baseWin + timeLeftAtSolve * c.perSecLeft + c.effBonus * eff;
        rows = [['Цепь замкнута', 'да ✔'], ['Осталось времени', timeLeftAtSolve.toFixed(1) + ' с'],
          ['Поворотов', `${moves} (минимум ${minMoves})`], ['Экономия поворотов', Math.round(eff * 100) + '%']];
      } else {
        coins = c.partialMax * progress;
        rows = [['Цепь замкнута', 'нет'], ['Прогресс цепи', Math.round(progress * 100) + '%'], ['Поворотов', moves]];
      }
      return { score: solved ? 100 + Math.round(timeLeftAtSolve) : Math.round(progress * 100), coins, rows };
    },
    // для отладки/тестов (?debug)
    debug: { grid: () => grid, state: () => ({ solved, moves, minMoves, progress, r0, r1, n }) },
  };
}

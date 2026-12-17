// «Ловля импульса» — тиковый график: спокойно → импульс → откат. Войти и зафиксировать вовремя.
import { h } from '../ui.js';
import { rand } from './runner.js';

export default function pulse(env) {
  const c = env.cfg, tickSec = c.tickMs / 1000;
  let canvas, ctx, wrap, btnIn, btnOut, info;
  let price = 100, time = 0, acc = 0, lo = 90, hi = 110;
  const series = [{ t: 0, p: price }];
  let phase = { kind: 'calm', left: rand(...c.calm) };
  let cycle = { tStart: 0, base: null, peak: null, max: price, tEnd: null };
  let pos = null; const trades = []; let score = 0, flash = null;

  const say = (txt, cls) => { flash = { txt, cls, t: 0 }; };

  function setButtons() { btnIn.disabled = !!pos; btnOut.disabled = !pos; }

  function enter() {
    if (pos) return;
    pos = { entry: price, t: time, cycle };
    say('ВХОД ' + price.toFixed(2), 'in'); setButtons();
  }
  function exit(auto) {
    if (!pos) return;
    const pnl = ((price - pos.entry) / pos.entry) * 100;
    const pts = Math.round(pnl * c.pointsPerPct);
    trades.push({ entry: pos.entry, exit: price, pnl, pts, cycle: pos.cycle, auto });
    score += pts; env.setScore(Math.max(0, score));
    say((pnl >= 0 ? '+' : '') + pnl.toFixed(1) + '%' + (auto ? ' (выбило)' : ''), pnl >= 0 ? 'good' : 'bad');
    pos = null; setButtons();
  }

  function step() {
    time += tickSec;
    if (phase.kind === 'calm') price *= 1 + (Math.random() - 0.5) * 2 * c.calmVol + (100 - price) * c.revert * 0.1;
    else if (phase.kind === 'impulse') price *= 1 + rand(...c.impulseStep);
    else price *= 1 - rand(...c.crashStep);
    cycle.max = Math.max(cycle.max, price);
    series.push({ t: time, p: price });
    while (series.length && series[0].t < time - c.windowSec - 1) series.shift();

    phase.left -= tickSec;
    if (phase.left > 0) return;
    if (phase.kind === 'calm') { cycle.base = price; phase = { kind: 'impulse', left: rand(...c.impulse) }; }
    else if (phase.kind === 'impulse') { cycle.peak = price; phase = { kind: 'crash', left: rand(...c.crash) }; }
    else {
      cycle.tEnd = time;
      if (pos) exit(true);                          // откат закончился — позицию выбило
      cycle = { tStart: time, base: null, peak: null, max: price, tEnd: null };
      phase = { kind: 'calm', left: rand(...c.calm) };
    }
  }

  function draw() {
    const W = wrap.clientWidth, H = wrap.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) { canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const t1 = time, t0 = time - c.windowSec;
    const vis = series.filter(s => s.t >= t0 - 0.2);
    let mn = Infinity, mx = -Infinity;
    vis.forEach(s => { mn = Math.min(mn, s.p); mx = Math.max(mx, s.p); });
    const pad = Math.max(2, (mx - mn) * 0.15);
    lo += (mn - pad - lo) * 0.15; hi += (mx + pad - hi) * 0.15;
    const X = t => ((t - t0) / c.windowSec) * (W - 56), Y = p => H - 10 - ((p - lo) / (hi - lo)) * (H - 20);

    ctx.strokeStyle = 'rgba(255,255,255,.05)'; ctx.lineWidth = 1; ctx.beginPath();
    for (let i = 1; i < 5; i++) { ctx.moveTo(0, (H / 5) * i); ctx.lineTo(W, (H / 5) * i); }
    ctx.stroke();
    if (pos) {
      ctx.setLineDash([6, 5]); ctx.strokeStyle = '#d8b46b'; ctx.beginPath();
      ctx.moveTo(0, Y(pos.entry)); ctx.lineTo(W, Y(pos.entry)); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#d8b46b'; ctx.font = '10px -apple-system,sans-serif'; ctx.fillText('вход', 6, Y(pos.entry) - 4);
    }
    const last = series[series.length - 1], prev = series[Math.max(0, series.length - 6)];
    const up = last.p >= prev.p, col = up ? '#86d6ae' : '#e8737f';
    const grad = ctx.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, up ? 'rgba(134,214,174,.18)' : 'rgba(232,115,127,.18)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.beginPath();
    vis.forEach((s, i) => (i ? ctx.lineTo(X(s.t), Y(s.p)) : ctx.moveTo(X(s.t), Y(s.p))));
    ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.shadowColor = col; ctx.shadowBlur = 6; ctx.stroke(); ctx.shadowBlur = 0;
    ctx.lineTo(X(last.t), H); ctx.lineTo(X(vis[0].t), H); ctx.closePath(); ctx.fillStyle = grad; ctx.fill();
    ctx.beginPath(); ctx.arc(X(last.t), Y(last.p), 4.5, 0, 7); ctx.fillStyle = col; ctx.fill();
    ctx.fillStyle = '#f1efe9'; ctx.font = '600 13px -apple-system,sans-serif'; ctx.textAlign = 'right';
    ctx.fillText(price.toFixed(2), W - 4, Y(last.p) + 5); ctx.textAlign = 'left';

    if (flash) {
      flash.t += 1 / 60; if (flash.t > 1.1) flash = null;
      else {
        ctx.globalAlpha = 1 - flash.t / 1.1; ctx.font = '300 28px -apple-system,sans-serif'; ctx.textAlign = 'center';
        ctx.fillStyle = { good: '#86d6ae', bad: '#e8737f', in: '#d8b46b' }[flash.cls];
        ctx.fillText(flash.txt, W / 2, 46 - flash.t * 14); ctx.globalAlpha = 1; ctx.textAlign = 'left';
      }
    }
    info.textContent = pos ? `В позиции: ${(((price - pos.entry) / pos.entry) * 100).toFixed(1)}%` : 'Вне рынка';
    info.className = 'pl-info ' + (pos ? (price >= pos.entry ? 'good' : 'bad') : '');
  }

  return {
    mount(body) {
      canvas = h('canvas'); ctx = canvas.getContext('2d');
      wrap = h('div', { class: 'pl-chart' }, canvas);
      info = h('div', { class: 'pl-info' });
      btnIn = h('button', { class: 'btn good', onpointerdown: e => { e.preventDefault(); enter(); } }, 'ВОЙТИ');
      btnOut = h('button', { class: 'btn warn', onpointerdown: e => { e.preventDefault(); exit(false); } }, 'ЗАФИКСИРОВАТЬ');
      body.append(h('div', { class: 'pl-box' }, info, wrap, h('div', { class: 'pl-btns' }, btnIn, btnOut)));
      setButtons();
    },
    update(dt) {
      acc += dt;
      while (acc >= tickSec) { acc -= tickSec; step(); }
      draw();
    },
    result() {
      if (pos) exit(true);
      const rate = t => {
        const cy = t.cycle, base = cy.base ?? t.entry, peak = cy.peak ?? cy.max, rng = peak - base;
        return rng > 0 ? Math.max(-1.5, Math.min(1, (t.exit - t.entry) / rng)) : 0;
      };
      const catches = trades.map(rate);
      const clean = catches.filter(x => x >= c.cleanCatch).length;
      const coins = c.minReward + Math.max(0, score) * c.perPoint + clean * c.cleanBonus;
      const best = catches.length ? Math.max(...catches) : 0;
      return {
        score: Math.max(0, score), coins,
        rows: [['Сделок', trades.length], ['Чистых (поймано ≥55% импульса)', clean],
          ['Лучший захват импульса', Math.round(Math.max(0, best) * 100) + '%'],
          ['Выбито откатом', trades.filter(t => t.auto).length],
          ['Суммарный результат', (score >= 0 ? '+' : '') + score + ' п.']],
      };
    },
  };
}

// «Перехват пакета» — тапай пакеты, не трогай спам, избегай ловушек.
import { h } from '../ui.js';
import { rand } from './runner.js';

export default function packet(env) {
  const c = env.cfg, dur = 25;
  let field, comboEl, nodes = [], t = 0, spawnIn = 0.3;
  const st = { score: 0, combo: 0, maxCombo: 0, hits: 0, noise: 0, traps: 0, missed: 0 };

  const addScore = d => { st.score = Math.max(0, st.score + d); env.setScore(st.score); };
  const setCombo = n => { st.combo = n; st.maxCombo = Math.max(st.maxCombo, n); comboEl.textContent = n > 1 ? `COMBO ×${n}` : ''; };
  function pop(x, y, text, cls) {
    const p = h('div', { class: 'pk-pop ' + cls }, text);
    p.style.left = x + 'px'; p.style.top = y + 'px'; field.append(p);
    setTimeout(() => p.remove(), 700);
  }

  function spawn() {
    const w = field.clientWidth, size = c.nodeSize, r = Math.random();
    const type = r < c.weights.packet ? 'packet' : r < c.weights.packet + c.weights.noise ? 'noise' : 'trap';
    const label = { packet: 'PKT', noise: 'SPAM', trap: '✕' }[type];
    const el = h('div', { class: 'pk-node ' + type }, label);
    const node = { el, type, x: rand(4, Math.max(5, w - size - 4)), y: -size, v: rand(c.speedMin, c.speedMax) * (1 + (t / dur) * 0.5), dead: false };
    el.style.left = node.x + 'px';
    el.addEventListener('pointerdown', ev => { ev.preventDefault(); ev.stopPropagation(); hit(node); });
    field.append(el); nodes.push(node);
  }

  function hit(n) {
    if (n.dead) return;
    n.dead = true; n.el.remove();
    const x = n.x, y = n.y;
    if (n.type === 'packet') {
      const pts = c.packetPts + Math.min(st.combo, c.comboCap) * c.comboStep;
      st.hits++; setCombo(st.combo + 1); addScore(pts); pop(x, y, `+${pts}`, 'good');
    } else if (n.type === 'noise') {
      st.noise++; addScore(-c.noisePenalty); pop(x, y, `-${c.noisePenalty}`, 'meh');
    } else {
      st.traps++; setCombo(0); addScore(-c.trapPenalty); pop(x, y, `-${c.trapPenalty}`, 'bad');
      field.classList.add('hurt'); setTimeout(() => field.classList.remove('hurt'), 250);
    }
  }

  return {
    mount(body) {
      comboEl = h('div', { class: 'pk-combo' });
      field = h('div', { class: 'pk-field' }, comboEl);
      body.append(field);
    },
    update(dt) {
      t += dt; spawnIn -= dt;
      if (spawnIn <= 0) {
        spawn();
        spawnIn = (c.spawnMax + (c.spawnMin - c.spawnMax) * Math.min(1, t / dur)) * rand(0.8, 1.2);
      }
      const H = field.clientHeight;
      for (const n of nodes) {
        if (n.dead) continue;
        n.y += n.v * dt;
        n.el.style.transform = `translateY(${n.y}px)`;
        if (n.y > H) {
          n.dead = true; n.el.remove();
          if (n.type === 'packet') { st.missed++; setCombo(0); }
        }
      }
      nodes = nodes.filter(n => !n.dead);
    },
    result() {
      const clicks = st.hits + st.noise + st.traps;
      const acc = clicks ? st.hits / clicks : 0;
      const clean = st.traps === 0 && st.hits > 0;
      const coins = st.score * c.perScore * (c.accBase + (1 - c.accBase) * acc) * (clean ? c.cleanBonus : 1);
      return {
        score: st.score, coins,
        rows: [
          ['Пакетов перехвачено', st.hits], ['Пропущено', st.missed], ['Макс. комбо', st.maxCombo],
          ['Клики по спаму', st.noise], ['Попаданий в ловушки', st.traps],
          ['Точность', Math.round(acc * 100) + '%'], ['Без ловушек', clean ? `да (×${c.cleanBonus})` : 'нет'],
        ],
      };
    },
  };
}

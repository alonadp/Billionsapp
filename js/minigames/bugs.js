// «Охота за багами» — найди аномалии в строках логов.
import { h } from '../ui.js';
import { randInt, pick, shuffle } from './runner.js';

const SERVICES = ['net.core', 'gpu0', 'gpu1', 'auth', 'db.main', 'cache', 'fan.ctl', 'ssd0', 'vpn.tun', 'cron', 'api.gw', 'node.7', 'dns', 'mem'];
const hex4 = () => Array.from({ length: 4 }, () => '0123456789ABCDEF'[randInt(0, 15)]).join('');
const pad2 = n => String(n).padStart(2, '0');

const CORRUPT = {
  status: f => { f.status = pick(['FAIL', 'ERR', 'DEAD', 'CRIT']); },
  temp: f => { f.temp = pick([`${randInt(121, 240)}C`, '-40C', 'NaNC']); },
  load: f => { f.load = pick([`${randInt(101, 340)}%`, 'NaN%', '-7%']); },
  crc: f => { const s = hex4().split(''); s[randInt(0, 3)] = pick(['G', 'Z', '?', 'X']); f.crc = s.join(''); },
  mark: f => { f.status = pick(['null', 'undefined', 'OK??']); },
};

export default function bugs(env) {
  const c = env.cfg;
  let rows = [], found = 0, misses = 0, score = 0, bugTotal = 0, timeAtDone = 0, done = false, list;

  function gen() {
    const base = randInt(8, 23) * 3600 + randInt(0, 3000);
    const svcs = shuffle([...SERVICES]).slice(0, c.lines);
    const data = svcs.map((svc, i) => {
      const s = base + i * randInt(1, 9);
      return { svc, ts: `${pad2(Math.floor(s / 3600) % 24)}:${pad2(Math.floor(s / 60) % 60)}:${pad2(s % 60)}`,
        temp: `${randInt(32, 68)}C`, load: `${randInt(5, 88)}%`, crc: hex4(), status: pick(['OK', 'UP', 'IDLE', 'READY']), bug: false };
    });
    bugTotal = randInt(c.bugsMin, c.bugsMax);
    const kinds = shuffle(Object.keys(CORRUPT)).slice(0, bugTotal);
    shuffle([...data.keys()]).slice(0, bugTotal).forEach((idx, k) => { CORRUPT[kinds[k]](data[idx]); data[idx].bug = true; });
    return data;
  }

  function click(r) {
    if (done || r.found) return;
    if (r.bug) {
      r.found = true; found++; r.el.classList.add('found');
      score += c.bugPts + Math.round(env.timeLeft * 2);
      if (found >= bugTotal) { done = true; timeAtDone = env.timeLeft; env.after(500, () => env.finish()); }
    } else {
      misses++; score = Math.max(0, score - c.missPts); env.addTime(-c.missPenaltySec);
      r.el.classList.add('miss'); setTimeout(() => r.el.classList.remove('miss'), 350);
    }
    env.setScore(score);
  }

  return {
    mount(body) {
      rows = gen();
      list = h('div', { class: 'bg-list' });
      rows.forEach(r => {
        r.el = h('div', { class: 'bg-row' },
          h('span', { class: 'ts' }, r.ts), h('span', { class: 'svc' }, r.svc),
          h('span', {}, 't=' + r.temp), h('span', {}, 'ld=' + r.load), h('span', {}, 'crc=' + r.crc), h('span', { class: 'st' }, r.status));
        r.el.addEventListener('pointerdown', e => { e.preventDefault(); click(r); });
        list.append(r.el);
      });
      body.append(h('div', { class: 'bg-box' },
        h('p', { class: 'hint' }, `Найди все аномалии: ${bugTotal} шт. Ложный клик — штраф −${c.missPenaltySec} с.`), list));
    },
    update() {},
    result() {
      const all = found >= bugTotal;
      const coins = Math.max(0, found * c.perBug + (all ? timeAtDone * c.perSecLeft : 0) - misses * c.missCoins);
      return {
        score, coins,
        rows: [['Найдено багов', `${found} / ${bugTotal}`], ['Ложных кликов', misses],
          ['Осталось времени', all ? timeAtDone.toFixed(1) + ' с' : '—']],
      };
    },
    debug: { rows: () => rows },
  };
}

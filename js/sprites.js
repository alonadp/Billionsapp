// Изометрические модели предметов из «боксов».
// Координаты в клетках внутри footprint (w×d), z и h — в пикселях.
// faces: переопределение цвета граней (строка или функция времени) — для экранов/светодиодов.
const led = (a, b, speed = 3, phase = 0) => t => (Math.sin(t * speed + phase) > 0 ? a : b);

export const SPRITES = {
  pc: [
    { x: 0, y: 0, w: 1, d: 1, z: 0, h: 18, c: '#8a5a2b' },
    { x: 2, y: 0, w: 1, d: 1, z: 0, h: 18, c: '#8a5a2b' },
    { x: 0, y: 0, w: 3, d: 1.2, z: 18, h: 3, c: '#6b4423' },
    { x: 0.35, y: 0.35, w: 0.9, d: 0.3, z: 21, h: 15, c: '#1c2230', faces: { left: '#7fe8ff', right: '#37a9cc' }, glow: '#4ad8ff' },
    { x: 0.5, y: 0.8, w: 0.8, d: 0.35, z: 21, h: 1.5, c: '#2b2f3d' },
    { x: 1.95, y: 0.3, w: 0.6, d: 0.7, z: 21, h: 20, c: '#222838', faces: { right: t => `hsl(${(t * 60) % 360},90%,60%)`, left: '#2c3350' }, glow: '#9b6bff' },
    // кресло
    { x: 1.2, y: 1.5, w: 0.2, d: 0.2, z: 0, h: 9, c: '#222' },
    { x: 0.9, y: 1.2, w: 0.8, d: 0.75, z: 9, h: 3, c: '#4a4a55' },
    { x: 0.9, y: 1.8, w: 0.8, d: 0.15, z: 12, h: 13, c: '#3d3d49' },
  ],
  miner: [
    { x: 0.05, y: 0.05, w: 0.9, d: 0.9, z: 0, h: 12, c: '#2748a8' },
    { x: 0.15, y: 0.12, w: 0.7, d: 0.3, z: 12, h: 8, c: '#1b1f2b', faces: { left: led('#52ff9a', '#1f6b43', 4), right: '#1d3a2c' }, glow: '#3cff8a' },
    { x: 0.15, y: 0.55, w: 0.7, d: 0.3, z: 12, h: 8, c: '#1b1f2b', faces: { left: led('#52ff9a', '#1f6b43', 4, 2), right: '#1d3a2c' }, glow: '#3cff8a' },
    { x: 1.05, y: 1.05, w: 0.9, d: 0.9, z: 0, h: 12, c: '#1f7a43' },
    { x: 1.15, y: 1.12, w: 0.7, d: 0.3, z: 12, h: 8, c: '#1b1f2b', faces: { left: led('#ffb84d', '#6b4a1f', 3, 1), right: '#3a2c1d' }, glow: '#ffb03c' },
    { x: 1.15, y: 1.55, w: 0.7, d: 0.3, z: 12, h: 8, c: '#1b1f2b', faces: { left: led('#ffb84d', '#6b4a1f', 3, 3), right: '#3a2c1d' }, glow: '#ffb03c' },
    { x: 1.05, y: 0.05, w: 0.9, d: 0.9, z: 0, h: 9, c: '#a67c52' },
    { x: 1.25, y: 0.3, w: 0.5, d: 0.3, z: 9, h: 3, c: '#20242f', faces: { left: led('#7dd3ff', '#1f3c52', 5), right: '#20242f' } },
  ],
  bed: [
    { x: 0, y: 0, w: 3, d: 2, z: 0, h: 5, c: '#7a5233' },
    { x: 0.08, y: 0.1, w: 2.84, d: 1.8, z: 5, h: 3, c: '#c9ccd4' },
    { x: 0.15, y: 0.35, w: 0.7, d: 1.3, z: 8, h: 2.5, c: '#f1f1ee' },
    { x: 1.0, y: 0.1, w: 1.9, d: 1.8, z: 8, h: 1.5, c: '#8d8068' },
    { x: 0, y: 0, w: 0.12, d: 2, z: 5, h: 12, c: '#5f3f27' },
  ],
  kitchen: [
    { x: 0, y: 0, w: 0.9, d: 0.9, z: 0, h: 44, c: '#c8ccd2' },
    { x: 0.9, y: 0, w: 1.1, d: 1, z: 0, h: 14, c: '#7a5233' },
    { x: 1.0, y: 0.15, w: 0.6, d: 0.7, z: 14, h: 9, c: '#d9d9d4', faces: { left: '#262a33', right: '#b8b8b2' } },
    { x: 1.68, y: 0.35, w: 0.25, d: 0.25, z: 14, h: 9, c: '#aab0bb' },
    { x: 0.1, y: 1.3, w: 0.6, d: 0.6, z: 0, h: 12, c: '#3b3f4a' },
    { x: 1.2, y: 1.2, w: 0.7, d: 0.7, z: 0, h: 8, c: '#a67c52' },
    { x: 1.3, y: 1.3, w: 0.25, d: 0.25, z: 8, h: 5, c: '#e0a53a' },
    { x: 1.6, y: 1.5, w: 0.25, d: 0.25, z: 8, h: 5, c: '#e0602f' },
  ],
};

/** Повернуть набор боксов на rot*90° внутри footprint (w×d). */
export const Z_SCALE = 2.3; // вертикальный масштаб (z/h в описаниях — «условные» пиксели)

export function rotateModel(parts, w, d, rot) {
  let p = parts.map(q => ({ ...q, z: q.z * Z_SCALE, h: q.h * Z_SCALE })), W = w, D = d;
  for (let i = 0; i < rot; i++) {
    p = p.map(q => ({ ...q, x: D - q.y - q.d, y: q.x, w: q.d, d: q.w }));
    [W, D] = [D, W];
  }
  return { parts: depthSort(p), w: W, d: D };
}

/**
 * Порядок отрисовки боксов (painter's algorithm) через топологическую сортировку:
 * a рисуется раньше b, если a целиком «позади» (меньше x или y) или «под» (меньше z) b.
 */
export function depthSort(boxes) {
  const E = 1e-6, n = boxes.length;
  const before = (a, b) => {
    if (a.x + a.w <= b.x + E) return true;
    if (a.y + a.d <= b.y + E) return true;
    if (a.z + a.h <= b.z + E) return true;
    return false;
  };
  const after = Array.from({ length: n }, () => []);
  const indeg = Array(n).fill(0);
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    if (i === j) continue;
    if (before(boxes[i], boxes[j]) && !before(boxes[j], boxes[i])) { after[i].push(j); indeg[j]++; }
  }
  const out = [], q = [];
  for (let i = 0; i < n; i++) if (!indeg[i]) q.push(i);
  const seen = new Set();
  while (out.length < n) {
    if (!q.length) { // цикл (не должно быть) — берём первый необработанный
      for (let i = 0; i < n; i++) if (!seen.has(i)) { q.push(i); break; }
    }
    const i = q.shift(); if (seen.has(i)) continue;
    seen.add(i); out.push(boxes[i]);
    for (const j of after[i]) if (--indeg[j] === 0) q.push(j);
  }
  return out;
}

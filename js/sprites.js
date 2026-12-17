// Изометрические модели предметов из «боксов».
// Координаты в клетках внутри footprint (w×d), z и h — в пикселях.
// faces: переопределение цвета граней (строка или функция времени) — для экранов/светодиодов.
const led = (a, b, speed = 3, phase = 0) => t => (Math.sin(t * speed + phase) > 0 ? a : b);

const GOLD = '#e8c777', TEAL = '#8be3cf';
export const SPRITES = {
  pc: [
    { x: 0, y: 0, w: 1, d: 1, z: 0, h: 18, c: '#2b2c33' },
    { x: 2, y: 0, w: 1, d: 1, z: 0, h: 18, c: '#2b2c33' },
    { x: 0, y: 0, w: 3, d: 1.2, z: 18, h: 3, c: '#a28a66' },
    { x: 0.35, y: 0.35, w: 0.9, d: 0.3, z: 21, h: 15, c: '#14151a', faces: { left: '#bfeaff', right: '#6aa6c4' }, glow: '#8fd8ff' },
    { x: 0.5, y: 0.8, w: 0.8, d: 0.35, z: 21, h: 1.5, c: '#22232a' },
    { x: 1.95, y: 0.3, w: 0.6, d: 0.7, z: 21, h: 20, c: '#1b1c22', faces: { right: t => (Math.sin(t * 1.5) > 0 ? GOLD : '#a98a47'), left: '#262830' }, glow: GOLD },
    { x: 1.2, y: 1.5, w: 0.2, d: 0.2, z: 0, h: 9, c: '#15161a' },
    { x: 0.9, y: 1.2, w: 0.8, d: 0.75, z: 9, h: 3, c: '#34353d' },
    { x: 0.9, y: 1.8, w: 0.8, d: 0.15, z: 12, h: 13, c: '#2b2c33' },
  ],
  miner: [
    { x: 0.05, y: 0.05, w: 0.9, d: 0.9, z: 0, h: 12, c: '#2d3039' },
    { x: 0.15, y: 0.12, w: 0.7, d: 0.3, z: 12, h: 8, c: '#15161b', faces: { left: led(TEAL, '#2d5a50', 4), right: '#1a2a27' }, glow: TEAL },
    { x: 0.15, y: 0.55, w: 0.7, d: 0.3, z: 12, h: 8, c: '#15161b', faces: { left: led(TEAL, '#2d5a50', 4, 2), right: '#1a2a27' }, glow: TEAL },
    { x: 1.05, y: 1.05, w: 0.9, d: 0.9, z: 0, h: 12, c: '#383b45' },
    { x: 1.15, y: 1.12, w: 0.7, d: 0.3, z: 12, h: 8, c: '#15161b', faces: { left: led(GOLD, '#5e4d28', 3, 1), right: '#2c2616' }, glow: GOLD },
    { x: 1.15, y: 1.55, w: 0.7, d: 0.3, z: 12, h: 8, c: '#15161b', faces: { left: led(GOLD, '#5e4d28', 3, 3), right: '#2c2616' }, glow: GOLD },
    { x: 1.05, y: 0.05, w: 0.9, d: 0.9, z: 0, h: 9, c: '#8a7a62' },
    { x: 1.25, y: 0.3, w: 0.5, d: 0.3, z: 9, h: 3, c: '#16171c', faces: { left: led('#9fe6ff', '#2c4552', 5), right: '#16171c' } },
  ],
  bed: [
    { x: 0, y: 0, w: 3, d: 2, z: 0, h: 5, c: '#3a3d47' },
    { x: 0.08, y: 0.1, w: 2.84, d: 1.8, z: 5, h: 3, c: '#d4d3d0' },
    { x: 0.15, y: 0.35, w: 0.7, d: 1.3, z: 8, h: 2.5, c: '#f1efe9' },
    { x: 1.0, y: 0.1, w: 1.9, d: 1.8, z: 8, h: 1.5, c: '#59627a' },
    { x: 0, y: 0, w: 0.12, d: 2, z: 5, h: 12, c: '#2b2c33' },
  ],
  kitchen: [
    { x: 0, y: 0, w: 0.9, d: 0.9, z: 0, h: 44, c: '#b6b9c0' },
    { x: 0.9, y: 0, w: 1.1, d: 1, z: 0, h: 14, c: '#a28a66' },
    { x: 1.0, y: 0.15, w: 0.6, d: 0.7, z: 14, h: 9, c: '#d6d6d2', faces: { left: '#1d1e24', right: '#a9a9a6' } },
    { x: 1.68, y: 0.35, w: 0.25, d: 0.25, z: 14, h: 9, c: '#8d919b' },
    { x: 0.1, y: 1.3, w: 0.6, d: 0.6, z: 0, h: 12, c: '#26272d' },
    { x: 1.2, y: 1.2, w: 0.7, d: 0.7, z: 0, h: 8, c: '#8a7a62' },
    { x: 1.3, y: 1.3, w: 0.25, d: 0.25, z: 8, h: 5, c: '#e8c777' },
    { x: 1.6, y: 1.5, w: 0.25, d: 0.25, z: 8, h: 5, c: '#d9d6cc' },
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

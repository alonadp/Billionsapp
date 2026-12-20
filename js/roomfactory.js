// Выбор рендера комнаты: слоёные PNG (если манифест включён и файлы на месте) или 3D на Three.js.
export async function createRoom(canvas, state, hooks) {
  const param = new URLSearchParams(location.search).get('layers');       // ?layers=assets/x/manifest.json — для проверки
  const url = param || 'assets/layers/manifest.json';
  try {
    const res = await fetch(url, { cache: 'no-cache' });
    if (res.ok) {
      const man = await res.json();
      if (man.enabled || param) {
        const { LayerRoom } = await import('./layers.js');
        const base = url.slice(0, url.lastIndexOf('/') + 1);
        return await LayerRoom.create(canvas, state, hooks, man, base);
      }
    }
  } catch (e) { console.warn('слои недоступны, включаю 3D:', e.message); }
  const { Room } = await import('./room3d.js');
  return new Room(canvas, state, hooks);
}

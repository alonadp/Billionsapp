// Сборка SteelRock: в мини-апп попадает только то, что нужно игре. Серверный код бота, ключи и черновики сюда не копируются.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '..'), dist = path.join(here, 'dist');
const JS = ['config', 'state', 'logic', 'main', 'roomfactory', 'isoroom', 'sheets', 'ui'].map(n => `js/${n}.js`);

// Адрес приложения зависит от номера бота. Берём только номер, секретная часть ключа никуда не пишется.
const saved = path.join(here, '.tgcloud', 'credentials');
const token = process.env.TGCLOUD_TOKEN || (fs.existsSync(saved) ? JSON.parse(fs.readFileSync(saved, 'utf8')).token : '');
const app = (/^(app\d+):/.exec(token) || [])[1];
if (!app) { console.error('Сначала привяжите бота: npx tgcloud login'); process.exit(1); }
fs.mkdirSync(path.join(here, 'tgcloud/lib'), { recursive: true });      // git не хранит пустые папки
fs.writeFileSync(path.join(here, 'tgcloud/lib/app.js'), `export const APP_URL = 'https://${app}.tgcloud.ai/';\n`);

fs.rmSync(dist, { recursive: true, force: true });
const copy = f => { const to = path.join(dist, f); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(path.join(root, f), to); };
['index.html', 'css/style.css', ...JS].forEach(copy);
fs.readdirSync(path.join(root, 'js/minigames')).filter(f => f.endsWith('.js')).forEach(f => copy('js/minigames/' + f));
const data = JSON.parse(fs.readFileSync(path.join(root, 'art/rooms/layouts.json'), 'utf8'));
copy('art/rooms/layouts.json');
Object.values(data.rooms).forEach(r => { if (r.empty) copy('art/rooms/' + r.empty); if (r.front) copy('art/rooms/' + r.front); });
[...data.looks.wall, ...data.looks.floor].forEach(l => copy('art/rooms/' + l.image));
data.items.flatMap(i => (i.back ? [i, i.back] : [i])).forEach(i => { copy('art/rooms/' + i.image); if (i.shadow) copy('art/rooms/' + i.shadow.image); });
console.log('Собрано для https://' + app + '.tgcloud.ai/');

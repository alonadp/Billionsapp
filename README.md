# SteelRock (Telegram Mini App, прототип)

Чистый HTML5/CSS/JS (ES-модули, без сборки). Запуск: `python3 -m http.server` и открыть `index.html`
(для отладки: `?debug` — читы в меню ⚙). В Telegram подключается через `telegram-web-app.js`.

## Структура
- `js/config.js` — **весь баланс**: предметы, формулы дохода/сытости/попыток, параметры 4 мини-игр.
- `js/state.js` — состояние, localStorage, пересчёт по реальному времени (`catchUp`).
- `js/logic.js` — расчёты (`derive`, `advance`) и действия (забрать, улучшить, покормить).
- `js/sprites.js` — модели предметов из боксов (цвета, светящиеся грани, неоновые полосы).
- `js/isoroom.js` — рисованные комнаты слоями (сейчас в игре); выкладка: `deploy/steelrock.sh`.
- `js/room3d.js` — старая 3D-сцена на Three.js, не используется (неоновый low-poly + bloom): камера с границами, тапы, режим «Расстановка».
- `vendor/three` — Three.js (MIT), подключён через import map, сборка не нужна.
- `js/sheets.js`, `js/ui.js` — окна действий и UI-хелперы.
- `js/minigames/*` — оболочка (`runner.js`) и 4 игры: `packet`, `port`, `pulse`, `bugs`.

## Как добавить
- **Предмет:** запись в `config.items` + модель в `sprites.js` + билдер окна в `sheets.js`.
- **Мини-игра:** файл-фабрика `factory(env) → {mount, update, result}`, запись в `config.minigames` и `minigames/index.js`.

## Слоёная комната из ИИ-картинок
Альтернативный рендер: полнокадровые PNG-слои (`assets/layers/manifest.json`). Процесс и промпты — `art/PROMPTS.md`,
инструменты — `tools/chroma_key.py` (зелёный фон → прозрачность) и `tools/composite.py` (проверка стыковки слоёв).
Поставьте `"enabled": true` в манифесте — игра переключится с 3D на слои. Проверка без включения: `?layers=путь/к/manifest.json`.

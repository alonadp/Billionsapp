# Генерация комнаты по слоям

Генератор картинок я отсюда запустить не могу — промпты ниже вы прогоняете в своём (Nano Banana / GPT-Image / Flux Kontext / Midjourney Edit),
а готовые файлы кладёте в `assets/layers/`. Игра сама подхватит их через `assets/layers/manifest.json`.

## Готово: слой `shell.png`
Пустая комната из `art/room_empty.png` уже дополнена до 9:16 (`tools/pad_to_916.py`) и лежит в `assets/layers/shell.png`.
**Следующий шаг:** загрузите `assets/layers/shell.png` в генератор и попросите «добавить мебель, комнату не менять» — получите главную картинку в том же кадре 9:16.
Из неё режем слои предметов (таблица ниже). После этого подгоняем `anchor`/`foot` в манифесте под реальные места предметов.

## Главное правило: слои режем ИЗ ОДНОЙ главной картинки
Генераторы не умеют стабильно рисовать отдельные предметы «в тот же ракурс и масштаб». Поэтому:
1. Генерируем **одну главную картинку** (`art/reference.jpg` — уже есть, это ваша; можно взять другую).
2. Каждый слой получаем **редактированием этой же картинки** (режим «edit / reference image»): «оставь только X, остальное залей зелёным».
3. Все слои — **тот же размер, тот же кадр 9:16**, без обрезки. Тогда позиционировать ничего не надо — слои совпадают пиксель в пиксель.
4. Зелёный фон превращаем в прозрачность скриптом: `python3 tools/chroma_key.py вход.png assets/layers/pc.png`.
5. Проверяем стыковку: `python3 tools/composite.py` → `art/preview.png`.

Плашки («LVL 1 / TAP TO CODE», «+10 COIN/hr») **не генерируем** — ИИ портит буквы. Они рисуются кодом поверх сцены.

## Главная картинка (если нужна новая)
Ваш промпт целиком, но **без плашек HUD** (удалите фразы про tooltip pills и надписи):
> Mobile game concept, isometric 3D cutaway diorama of a small cozy-grungy bedroom, centered on a solid dark slate-blue background (#14222E), vertical 9:16.
> Stylized semi-realistic 3D render, soft ambient occlusion, warm indoor light vs cool neon city glow through a small night window. Wooden desk with dual-monitor
> gaming PC (subtle RGB), messy cables, ramen cups, energy drinks, ergonomic chair, unmade bed, radiator, backpack, whiteboard with crypto flowcharts, posters on
> peeling beige walls, sleeping cat on a cardboard box, mini fridge with microwave, Wi-Fi router on a crate, two DIY GPU mining rigs in milk crates with cyan cables.
> No text overlays, no UI, no watermark. Fixed camera, no perspective distortion.

## Общий хвост для каждого слоя (вставлять в конец)
> Use the attached image as the exact source. Keep the SAME canvas size, 9:16 framing, camera angle, scale, perspective and lighting.
> Do NOT move, resize, redraw, restyle or re-light anything that you keep. Output a full-frame image. Fill every removed area with flat pure chroma green #00FF00
> (no gradients, no shadows on the green, no green spill on edges). No text, no UI, no watermark.

## Слои (z-порядок снизу вверх)
| Файл | Что остаётся | Промпт (до общего хвоста) |
|---|---|---|
| `shell.png` | пустая комната | Remove ALL furniture, props, cables, the cat and the window glow overlay. Keep only the room shell: floor, both walls, window, posters, whiteboard, radiator, baseboards, and the dark background. Inpaint the wall/floor areas that were hidden behind objects so the empty room looks natural. (Фон #14222E оставить, НЕ зелёный.) |
| `pc.png` | стол с ПК | Keep ONLY the wooden desk on crates with the dual-monitor PC, keyboard, mouse, ramen cups, cans, sticky notes, cables on the desk and the office chair. Everything else pure green. |
| `bed.png` | кровать | Keep ONLY the bed with blanket and pillow, the backpack beside it and the books under it. Everything else pure green. |
| `kitchen.png` | кухня | Keep ONLY the mini fridge, microwave, kettle, ramen cups on top, trash bin and the cardboard box with the sleeping cat. Everything else pure green. |
| `miner.png` | майнинг | Keep ONLY the two DIY GPU mining rigs in milk crates with glowing cyan cables, the power strip, the cardboard box with the Wi-Fi router. Everything else pure green. |
| `glow_window.png` | неон из окна | Keep ONLY the glowing neon city view inside the window panes (pure window glass area), everything else pure BLACK #000000 (this layer is drawn with additive blending). |
| `glow_screens.png` | свет мониторов/RGB | Keep ONLY the emissive light: monitor screens, RGB fans, router LEDs, cyan cable glow. Everything else pure BLACK #000000. |

## Уровни предметов (по желанию)
Для каждого предмета можно сделать варианты по уровню (`pc_l4.png`, `pc_l8.png` …) — игра берёт самый высокий вариант ≤ текущего уровня.
Промпт: «Edit the attached layer image: same object, same position, same footprint, same camera and lighting, same green background — but upgraded to tier N:
<что добавить: more GPUs and RGB / third monitor / bigger fridge / luxury bedding>. Do not change anything else.»

## Подгонка под игру
- Размер любой: слои растягиваются на весь кадр, главное — **одинаковое соотношение сторон у всех файлов**.
- Точки плашек и «пол» для расстановки — в `assets/layers/manifest.json` (доли от кадра 0..1).
- Когда файлы лежат на месте, поставьте `"enabled": true` в манифесте. Пока `false` — работает 3D-комната.


## Рисованная манера (art/collection_hand)
Перерисовка готовых слоёв на ключевом фоне, форма и размер прежние; затем средний цвет и контраст вещи подтягиваются к исходному слою на 72%.

```
The attached image is one game object on a flat {key} chroma-key background. Repaint it in a new art style: hand-painted 2D game illustration, like a detailed cozy indie game background: visible brush texture, thin dark brown ink outlines of uneven thickness,
muted dusty slightly desaturated colors, soft painted shadows inside the object. NOT a 3D render, NOT glossy, NOT plastic, no perfect clean surfaces.
{wear}
Neutral white balance, no yellow filter. Keep the SAME object, the same type of details, the same colors in general, and EXACTLY the same position, size, isometric angle and outline. {txt}
The background stays a perfectly flat solid {key} color, no shadow, no floor, no paper texture on it, no {word} tint on the object.
```
Износ по стилям:
- coder: The object is old, cheap and really used: scratches, chipped corners, stains, dust, faded paint, small dents, slightly uneven edges, wrinkled fabric, a bit of tape or a patch where it makes sense.
- neon: The object is used every day: light scratches, fingerprints, dust, small stickers, worn edges, wrinkled fabric, uneven soft neon glow.
- gold: The object is luxurious but lived-in: aged gold with patina in the grooves, small scuffs, wrinkled fabric, uneven painted highlights instead of mirror shine.
- коты, растения, еда: It is clean and healthy: no dirt, no stains, no scratches. Soft uneven painted strokes.
- комната Кодера: light warm grey-beige plaster, mostly clean and evenly lit, with only a few thin cracks and two or three small peeling patches, no water stains, no dark grime. Floor: warm brown worn walnut planks with light scratches
- уточнения:
  - bed_common: The bed is unmade: a crumpled grey-beige wool blanket thrown over it unevenly with deep folds, one corner hanging down over the side, white wrinkled sheet visible, dented pillows. Only light wear on the wood, no stains.
  - chair_common: A patch of brown tape on the seat.
  - desk_common: Only a few coffee rings and scratches. The monitor is switched on: the screen is the brightest spot, very bright white-cyan with thin code lines and a soft light on the keyboard. The PC tower fans glow bright rainbow colors.
  - whiteboard: The board surface stays bright clean white, marker drawings stay saturated and colorful.
  - rig_blue: Only light wear. The fans glow bright cyan, graphics cards are clearly readable with light edges.
  - rig_red: Only light wear. The fans glow bright violet and orange, graphics cards are clearly readable with light edges.
- красная ферма это перекрашенная синяя, экран и вентиляторы подсвечиваются кодом

# roombot — бот для генерации одинаковых по форме вариантов комнаты

**Задача:** много вариантов дизайна ОДНОЙ комнаты — тот же кадр 1080×1920, тот же силуэт, стены, пол, окно; меняются только материалы,
цвета и свет. Потом в этот же кадр отдельно генерируется мебель.

## Как гарантируется «одинаковость»
Генератор картинок не умеет гарантировать геометрию, поэтому ей не доверяем, а проверяем и принудительно возвращаем:
1. **Один эталон** (`base/room_base.png`) подаётся в каждый запрос; в промпте жёсткий блок `LOCK` (что нельзя менять) и отдельно `CHANGE` (что менять).
2. **Проверка результата по эталону:** IoU силуэта комнаты, сдвиг центроида, корреляция грубой карты границ (углы стен, кромка пола, окно). Не прошёл — повтор (до `MAX_ATTEMPTS`), иначе отказ.
3. **Склейка:** внутри силуэта — результат генератора, снаружи — пиксель в пиксель эталонный фон. Размер кадра всегда 1080×1920; другой формат — брак.
4. Тот же приём подходит для мебели: тот же эталон/кадр, отдельные задания, затем вырезка слоёв (`tools/chroma_key.py`).

## Установка на сервер
```bash
sudo useradd -r -m roombot && sudo mkdir -p /var/lib/roombot && sudo chown roombot /var/lib/roombot
cd /opt/billions && python3 -m venv .venv && .venv/bin/pip install -r roombot/requirements.txt
sudo cp roombot/.env.example /etc/roombot.env && sudo chmod 600 /etc/roombot.env && sudo chown root:roombot /etc/roombot.env && sudo chmod 640 /etc/roombot.env
sudo nano /etc/roombot.env          # токен бота, ваш Telegram ID, ключ API
sudo cp roombot/billions-roombot.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now billions-roombot
journalctl -u billions-roombot -f
```
Бот работает через long polling — домен и открытые порты не нужны.

## Команды
`/room [стиль|random]`, `/batch N [стиль]`, `/styles`, `/gallery`, `/get ID`, `/approve ID` (копирует в `PUBLISH_PATH`, если задан).

## Калибровка (обязательно после первого запуска)
Пороги `MIN_IOU / MAX_DRIFT_PX / MIN_CORR` подобраны на синтетике (перекрас + зерно проходит, сдвиг ≥ 6 px и масштаб ≥ 1% — нет).
Реальные стили (кирпич, тёмный неон) сильно меняют текстуру — если хорошие варианты бракуются, включите `KEEP_REJECTED=1`,
посмотрите значения в логе (`iou=… corr=…`) и ослабьте `MIN_CORR`. Если плохие проходят — ужесточите.

## Тесты
`python -m pytest roombot/tests -q` (без сети, провайдеры — на моках).

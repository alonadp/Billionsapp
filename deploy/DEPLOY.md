# Деплой на OVH (всё делается с iPhone)

Нужны: домен (или поддомен) с A-записью на IP сервера и HTTPS — Telegram Mini App работает только по https.

## Вариант A — VPS / выделенный сервер (рекомендую)
1. В приложении SSH (Termius / Blink Shell) подключитесь к серверу.
2. Скачайте и запустите установку:
   ```
   curl -O https://raw.githubusercontent.com/alonadp/billionsapp/claude/affectionate-hypatia-x1fp9r/deploy/setup.sh
   sudo bash setup.sh game.ваш-домен.ru
   ```
   Caddy сам выпустит сертификат. Порты 80 и 443 должны быть открыты.
3. Обновление после новых версий: `sudo bash /var/www/billions/deploy/update.sh`

## Вариант B — обычный веб-хостинг OVH (без SSH)
Загрузите содержимое репозитория (папки `css`, `js`, `vendor` и файл `index.html`) в `www/` через FTP
(на iPhone: Termius SFTP, Documents by Readdle или Working Copy). HTTPS включите в панели OVH (SSL для домена).

## Подключение в Telegram
@BotFather → `/newapp` (или `/newbot`, затем Menu Button) → укажите URL `https://game.ваш-домен.ru`.

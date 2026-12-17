#!/usr/bin/env bash
# Установка на VPS (Ubuntu/Debian) с OVH: Caddy сам получит HTTPS-сертификат.
# Запуск:  sudo bash setup.sh game.example.com
set -euo pipefail
DOMAIN="${1:?Укажите домен: sudo bash setup.sh game.example.com}"
REPO="https://github.com/alonadp/billionsapp.git"
BRANCH="${BRANCH:-claude/affectionate-hypatia-x1fp9r}"
DIR=/var/www/billions

apt-get update -y && apt-get install -y git debian-keyring debian-archive-keyring apt-transport-https curl gpg
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy.list
  apt-get update -y && apt-get install -y caddy
fi

[ -d "$DIR/.git" ] || git clone --branch "$BRANCH" "$REPO" "$DIR"
git -C "$DIR" fetch origin "$BRANCH" && git -C "$DIR" checkout "$BRANCH" && git -C "$DIR" reset --hard "origin/$BRANCH"

cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
    root * $DIR
    encode gzip
    file_server
    header /vendor/* Cache-Control "public, max-age=604800"
}
CADDY
systemctl restart caddy
echo "Готово: https://$DOMAIN"

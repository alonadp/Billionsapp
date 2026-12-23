#!/usr/bin/env bash
# Выложить мини-апп SteelRock в Telegram Serverless. Первый запуск спросит ключ (CLI Access из BotFather), ввод скрыт.
# Запуск:  sudo bash /opt/billions/deploy/steelrock.sh
set -euo pipefail
umask 077
V=v22.23.5; NODE=/opt/steelrock-node
case "$(uname -m)" in
  x86_64) A=x64; SUM=cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8 ;;
  aarch64) A=arm64; SUM=2babb9eb5264860d540849f4b064a6fbdebcdc323657d9d382ce23d313fd5e09 ;;
  *) echo "Неизвестный процессор: $(uname -m)"; exit 1 ;;
esac
if ! "$NODE/bin/node" -v 2>/dev/null | grep -qx "$V"; then     # отдельный Node: системный не трогаем
  echo "Ставлю Node $V"
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  curl -fsSL "https://nodejs.org/dist/$V/node-$V-linux-$A.tar.xz" -o "$T/node.tar.xz"
  echo "$SUM  $T/node.tar.xz" | sha256sum -c --quiet
  mkdir -p "$NODE" && tar -xJf "$T/node.tar.xz" -C "$NODE" --strip-components=1
fi
export PATH="$NODE/bin:$PATH"
cd "$(dirname "$0")/../cloud"
npm ci --ignore-scripts --no-audit --no-fund --silent
[ -f .tgcloud/credentials ] || npx --no-install tgcloud login
npm run --silent build
npx --no-install tgcloud push
echo "Готово. Откройте бота и отправьте /start"

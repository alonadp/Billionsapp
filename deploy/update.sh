#!/usr/bin/env bash
# Обновление на сервере после новых коммитов:  sudo bash /var/www/billions/deploy/update.sh
set -euo pipefail
DIR=/var/www/billions; BRANCH="${BRANCH:-claude/affectionate-hypatia-x1fp9r}"
git -C "$DIR" fetch origin "$BRANCH" && git -C "$DIR" reset --hard "origin/$BRANCH" && echo "Обновлено"

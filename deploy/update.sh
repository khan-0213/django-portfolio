#!/usr/bin/env bash
# Serverdagi loyihani GitHub'dan yangilash skripti:
# Ishga tushirish: sudo bash /var/www/portfolio/deploy/update.sh

set -euo pipefail

APP_DIR="/var/www/portfolio"
cd "$APP_DIR"

echo "1/5: GitHub'dan yangi kod olinmoqda..."
git -c safe.directory="$APP_DIR" pull origin main

echo "2/5: Python paketlari tekshirilmoqda..."
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt"

echo "3/5: Migratsiya va static fayllar yangilanmoqda..."
set -a
source "$APP_DIR/.env"
set +a
"$APP_DIR/venv/bin/python" manage.py migrate --noinput
"$APP_DIR/venv/bin/python" manage.py collectstatic --noinput

echo "4/5: Fayl ruxsatlari to'g'rilanmoqda..."
chown -R www-data:www-data "$APP_DIR"

echo "5/5: Gunicorn qayta ishga tushirilmoqda..."
systemctl restart portfolio
systemctl status portfolio --no-pager

echo "Tayyor! Loyiha muvaffaqiyatli yangilandi."

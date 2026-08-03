#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR=/opt/ai-smart-home
CONFIG_DIR=/etc/ai-smart-home

test -f "$PROJECT_DIR/backend/requirements.txt"
python3 -m venv "$PROJECT_DIR/backend/.venv"
"$PROJECT_DIR/backend/.venv/bin/pip" install -r "$PROJECT_DIR/backend/requirements.txt"
cd "$PROJECT_DIR/frontend"
npm ci
npm run build
install -d -m 0750 "$CONFIG_DIR"
install -d -m 0750 "$CONFIG_DIR/certs"
if [[ ! -f "$CONFIG_DIR/certs/privkey.pem" ]]; then
    openssl req -x509 -nodes -newkey rsa:2048 -days 825 \
        -keyout "$CONFIG_DIR/certs/privkey.pem" \
        -out "$CONFIG_DIR/certs/fullchain.pem" \
        -subj "/CN=ai-smart-home.local"
    chmod 640 "$CONFIG_DIR/certs/privkey.pem" "$CONFIG_DIR/certs/fullchain.pem"
fi
install -m 0644 "$PROJECT_DIR/deploy/raspberry-pi/ai-smart-home-backend.service" /etc/systemd/system/
install -m 0644 "$PROJECT_DIR/deploy/raspberry-pi/ai-smart-home-scheduler.service" /etc/systemd/system/
install -m 0644 "$PROJECT_DIR/deploy/raspberry-pi/nginx.conf" /etc/nginx/sites-available/ai-smart-home
ln -sfn /etc/nginx/sites-available/ai-smart-home /etc/nginx/sites-enabled/ai-smart-home
systemctl daemon-reload

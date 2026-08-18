#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Запустите от root: sudo bash scripts/install.sh" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y ca-certificates curl python3 python3-cryptography

if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
fi

systemctl enable --now docker

FAKE_TLS_DOMAIN="${FAKE_TLS_DOMAIN:-www.cloudflare.com}"
MTG_PORT="${MTG_PORT:-443}"
XRAY_PORT="${XRAY_PORT:-8443}"
COMPOSE_PROFILES="${COMPOSE_PROFILES:-youtube}"

PUBLIC_IP="${PUBLIC_IP:-}"
if [[ -z "${PUBLIC_IP}" ]]; then
  PUBLIC_IP="$(curl -4 -fsS --max-time 15 https://api.ipify.org || true)"
fi
if [[ -z "${PUBLIC_IP}" ]]; then
  PUBLIC_IP="$(curl -4 -fsS --max-time 15 https://ifconfig.me || true)"
fi
if [[ -z "${PUBLIC_IP}" ]]; then
  echo "Не удалось определить публичный IPv4. Задайте PUBLIC_IP=x.x.x.x" >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  eval "$(python3 scripts/generate_secrets.py --domain "${FAKE_TLS_DOMAIN}")"
  cat > .env <<EOF
PUBLIC_IP=${PUBLIC_IP}
MTG_PORT=${MTG_PORT}
XRAY_PORT=${XRAY_PORT}
FAKE_TLS_DOMAIN=${FAKE_TLS_DOMAIN}
MTG_SECRET=${MTG_SECRET}
XRAY_UUID=${XRAY_UUID}
XRAY_PRIVATE_KEY=${XRAY_PRIVATE_KEY}
XRAY_PUBLIC_KEY=${XRAY_PUBLIC_KEY}
XRAY_SHORT_ID=${XRAY_SHORT_ID}
COMPOSE_PROFILES=${COMPOSE_PROFILES}
EOF
  chmod 600 .env
else
  # shellcheck disable=SC1091
  set -a
  source .env
  set +a
  PUBLIC_IP="${PUBLIC_IP}"
fi

set -a
source .env
set +a

python3 scripts/render.py mtg/mtg.toml.template mtg/mtg.toml
python3 scripts/render.py xray/server.json.template xray/server.json
mkdir -p clients/generated
python3 scripts/render.py clients/v2ray-youtube.json.template clients/generated/v2ray-youtube.json
chmod 600 mtg/mtg.toml xray/server.json

if command -v ufw >/dev/null 2>&1; then
  ufw allow OpenSSH || ufw allow 22/tcp || true
  ufw allow "${MTG_PORT}/tcp" || true
  if [[ "${COMPOSE_PROFILES}" == *youtube* ]]; then
    ufw allow "${XRAY_PORT}/tcp" || true
  fi
  ufw --force enable || true
fi

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  echo "docker compose не найден после установки Docker" >&2
  exit 1
fi

"${COMPOSE[@]}" up -d

echo
python3 scripts/show_access.py
echo
echo "Готово. Проверка: docker compose ps"

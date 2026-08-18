#!/usr/bin/env python3
"""Печатает ссылки для Telegram и (если включено) YouTube."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import quote, urlencode


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def telegram_links(ip: str, port: str, secret: str) -> tuple[str, str]:
    query = urlencode({"server": ip, "port": port, "secret": secret})
    https = f"https://t.me/proxy?{query}"
    tg = f"tg://proxy?{query}"
    return https, tg


def vless_link(env: dict[str, str]) -> str:
    query = urlencode(
        {
            "encryption": "none",
            "flow": "xtls-rprx-vision",
            "security": "reality",
            "sni": env["FAKE_TLS_DOMAIN"],
            "fp": "chrome",
            "pbk": env["XRAY_PUBLIC_KEY"],
            "sid": env["XRAY_SHORT_ID"],
            "type": "tcp",
        }
    )
    name = quote("youtube-nl")
    return (
        f"vless://{env['XRAY_UUID']}@{env['PUBLIC_IP']}:{env['XRAY_PORT']}"
        f"?{query}#{name}"
    )


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    env_path = root / ".env"
    if not env_path.exists():
        print("Сначала запустите scripts/install.sh на VPS.", file=sys.stderr)
        return 1

    env = load_env(env_path)
    required = ["PUBLIC_IP", "MTG_PORT", "MTG_SECRET"]
    missing = [key for key in required if not env.get(key)]
    if missing:
        print("в .env нет: " + ", ".join(missing), file=sys.stderr)
        return 1

    https, tg = telegram_links(env["PUBLIC_IP"], env["MTG_PORT"], env["MTG_SECRET"])
    print("=== Telegram (только внутри приложения) ===")
    print(https)
    print(tg)
    print()
    print("Android / ПК: откройте https-ссылку в Telegram или")
    print("Настройки → Данные и память → Использовать прокси → Добавить → MTProto")
    print(f"  сервер: {env['PUBLIC_IP']}")
    print(f"  порт:   {env['MTG_PORT']}")
    print(f"  secret: {env['MTG_SECRET']}")

    profiles = env.get("COMPOSE_PROFILES", "")
    youtube_ready = "youtube" in profiles.split(",") and all(
        env.get(key)
        for key in (
            "XRAY_UUID",
            "XRAY_PUBLIC_KEY",
            "XRAY_SHORT_ID",
            "XRAY_PORT",
            "FAKE_TLS_DOMAIN",
        )
    )
    if youtube_ready:
        print()
        print("=== YouTube (не MTProto, отдельный клиент) ===")
        print(vless_link(env))
        print()
        print("Android: v2rayNG → импорт ссылки, маршрутизация geosite:youtube")
        print("ПК:      v2rayN  → импорт ссылки, те же правила")
        print(f"Готовый JSON: {root / 'clients' / 'generated' / 'v2ray-youtube.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

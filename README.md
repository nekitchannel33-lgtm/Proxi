# Proxi

Личный прокси для **Telegram** и **YouTube** с VPS в Нидерландах.

- Только **ваш ПК и Android-телефон**.
- Telegram идёт **только внутри приложения** через MTProto (FakeTLS).
- YouTube — отдельным клиентом (v2rayNG / v2rayN), остальной трафик не трогаем.
- Панель управления не нужна.

Без своего VPS это не заработает: Cursor и этот репозиторий не являются сервером в Европе.

## Что купить

Самый бюджетный рабочий вариант: **VDSina Amsterdam**, тариф **1 core / 1 GB / 10 GB / $2.10 в месяц**.

Пошаговая покупка: [docs/buy-nl-vps.md](docs/buy-nl-vps.md)

| Параметр | Значение |
| --- | --- |
| Провайдер | [VDSina](https://www.vdsina.com/ru/pricing/standard) |
| Страна | **Нидерланды / Amsterdam** (не РФ и не РБ) |
| ОС | Ubuntu 24.04, без панелей |
| Ресурсы | 1 vCPU, 1 GB RAM, 10 GB |
| Трафик | 1 TB / месяц |
| Сеть | **публичный IPv4** обязателен |

Запасной вариант: [Timeweb Cloud NL-15](https://timeweb.cloud/services/vds-vps?location=nl) (~639 ₽/мес).

После оплаты пришлите в чат **IPv4**. Пароль root в чат лучше не писать.

## Установка на VPS

По SSH под root:

```bash
apt-get update && apt-get install -y git
git clone -b cursor/nl-mtproto-youtube-proxy-5f1b https://github.com/nekitchannel33-lgtm/Proxi.git
cd Proxi
sudo bash scripts/install.sh
```

Скрипт поставит Docker, откроет порты, поднимет сервисы и напечатает ссылки.

Показать ссылки ещё раз:

```bash
python3 scripts/show_access.py
```

## Telegram — ПК и Android

1. Откройте напечатанную ссылку `https://t.me/proxy?...` прямо в Telegram.
2. Или вручную: **Настройки → Данные и память → Использовать прокси → Добавить прокси → MTProto**.
3. Включите прокси. Остальные приложения его не увидят.

Это и есть смена IP только для Telegram.

## YouTube — ПК и Android

MTProto YouTube открыть не умеет. Для роликов скрипт поднимает VLESS+Reality на порту `8443`.

- Android: [v2rayNG](https://github.com/2dust/v2rayNG) → импорт `vless://...` ссылки.
- Windows: [v2rayN](https://github.com/2dust/v2rayN) → тот же импорт.

Готовый клиентский JSON с маршрутами только на YouTube:

`clients/generated/v2ray-youtube.json`

В клиенте оставьте прокси **только для YouTube** (правила `geosite:youtube` уже в JSON). Telegram по-прежнему через MTProto внутри приложения.

Если YouTube не нужен:

```bash
# в .env на сервере
COMPOSE_PROFILES=
docker compose up -d
```

## Порты

| Порт | Зачем |
| --- | --- |
| 22 | SSH |
| 443 | MTProto для Telegram |
| 8443 | VLESS Reality только для YouTube |

## Безопасность

- Ссылки и secret не публикуйте. Это личный доступ.
- `.env`, `mtg/mtg.toml`, `xray/server.json` в git не попадают.
- Если IP заблокируют — достаточно пересоздать VPS и снова запустить `scripts/install.sh`.

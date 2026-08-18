#!/usr/bin/env python3
"""Генерирует FakeTLS-секрет mtg и ключи Xray Reality."""

from __future__ import annotations

import argparse
import base64
import json
import secrets
import subprocess
import sys
import uuid


def mtg_secret(domain: str) -> str:
    return "ee" + secrets.token_hex(16) + domain.encode("ascii").hex()


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def x25519_pair() -> tuple[str, str]:
    try:
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from cryptography.hazmat.primitives.serialization import (
            Encoding,
            NoEncryption,
            PrivateFormat,
            PublicFormat,
        )

        private = X25519PrivateKey.generate()
        private_raw = private.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        public_raw = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        return _b64url(private_raw), _b64url(public_raw)
    except Exception:
        pass

    output = subprocess.check_output(
        ["docker", "run", "--rm", "ghcr.io/xtls/xray-core:latest", "x25519"],
        text=True,
    )
    values: dict[str, str] = {}
    for line in output.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip().lower()] = value.strip()
    private_key = values.get("privatekey") or values.get("private key")
    public_key = (
        values.get("password")
        or values.get("publickey")
        or values.get("public key")
    )
    if not private_key or not public_key:
        raise RuntimeError("не удалось получить ключи x25519 из xray:\n" + output)
    return private_key, public_key


def build_secrets(domain: str) -> dict[str, str]:
    private_key, public_key = x25519_pair()
    return {
        "FAKE_TLS_DOMAIN": domain,
        "MTG_SECRET": mtg_secret(domain),
        "XRAY_UUID": str(uuid.uuid4()),
        "XRAY_PRIVATE_KEY": private_key,
        "XRAY_PUBLIC_KEY": public_key,
        "XRAY_SHORT_ID": secrets.token_hex(4),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="www.cloudflare.com")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = build_secrets(args.domain)
    if args.json:
        json.dump(data, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0
    for key, value in data.items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

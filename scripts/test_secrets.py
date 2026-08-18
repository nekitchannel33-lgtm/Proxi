#!/usr/bin/env python3
from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_secrets  # noqa: E402
import show_access  # noqa: E402


class SecretTests(unittest.TestCase):
    def test_mtg_secret_format(self) -> None:
        domain = "www.cloudflare.com"
        secret = generate_secrets.mtg_secret(domain)
        self.assertTrue(secret.startswith("ee"))
        self.assertTrue(secret.endswith(domain.encode().hex()))
        self.assertEqual(len(secret), 2 + 32 + len(domain) * 2)

    def test_x25519_pair_roundtrip(self) -> None:
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        import base64

        private_b64, public_b64 = generate_secrets.x25519_pair()
        pad = lambda value: value + "=" * (-len(value) % 4)
        raw = base64.urlsafe_b64decode(pad(private_b64))
        derived = (
            X25519PrivateKey.from_private_bytes(raw)
            .public_key()
            .public_bytes(Encoding.Raw, PublicFormat.Raw)
        )
        self.assertEqual(base64.urlsafe_b64encode(derived).rstrip(b"=").decode(), public_b64)

    def test_x25519_pair_lengths(self) -> None:
        private, public = generate_secrets.x25519_pair()
        self.assertGreaterEqual(len(private), 43)
        self.assertGreaterEqual(len(public), 43)

    def test_render_templates(self) -> None:
        secrets = generate_secrets.build_secrets("www.cloudflare.com")
        secrets.update(
            {
                "PUBLIC_IP": "203.0.113.10",
                "MTG_PORT": "443",
                "XRAY_PORT": "8443",
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "mtg.toml"
            old = {key: os.environ.get(key) for key in secrets}
            os.environ.update(secrets)
            try:
                import json
                import render

                targets = [
                    (ROOT / "mtg" / "mtg.toml.template", out),
                    (
                        ROOT / "xray" / "server.json.template",
                        pathlib.Path(tmp) / "server.json",
                    ),
                    (
                        ROOT / "clients" / "v2ray-youtube.json.template",
                        pathlib.Path(tmp) / "client.json",
                    ),
                ]
                for src, dest in targets:
                    sys.argv = ["render.py", str(src), str(dest)]
                    self.assertEqual(render.main(), 0)
                    text = dest.read_text(encoding="utf-8")
                    self.assertNotIn("${", text)
                    if dest.suffix == ".json":
                        json.loads(text)
            finally:
                for key, value in old.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

    def test_telegram_links(self) -> None:
        secret = generate_secrets.mtg_secret("www.cloudflare.com")
        https, tg = show_access.telegram_links("203.0.113.10", "443", secret)
        self.assertIn("https://t.me/proxy?", https)
        self.assertIn("tg://proxy?", tg)
        self.assertIn(secret, https)
        self.assertIn("203.0.113.10", https)


if __name__ == "__main__":
    unittest.main()

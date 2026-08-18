#!/usr/bin/env python3
"""Подставляет ${VAR} из окружения в шаблон."""

from __future__ import annotations

import os
import re
import sys


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: render.py TEMPLATE OUT", file=sys.stderr)
        return 2

    template_path, out_path = sys.argv[1], sys.argv[2]
    with open(template_path, encoding="utf-8") as handle:
        text = handle.read()
    missing: list[str] = []

    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in os.environ or os.environ[key] == "":
            missing.append(key)
            return match.group(0)
        return os.environ[key]

    rendered = re.sub(r"\$\{([A-Z0-9_]+)\}", repl, text)
    if missing:
        print("нет переменных: " + ", ".join(sorted(set(missing))), file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

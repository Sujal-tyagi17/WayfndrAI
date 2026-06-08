"""Simple .env loader for local development.

This loads KEY=VALUE pairs from a `.env` file into `os.environ` if the key
is not already set. It is deliberately minimal to avoid adding dependencies.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


def _parse_lines(lines: Iterable[str]) -> dict:
    data = {}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        data[key] = val
    return data


def load_dotenv(dotenv_path: str | None = None) -> int:
    """Load the .env file into environment. Returns number of variables set."""
    path = Path(dotenv_path or Path.cwd() / ".env")
    if not path.exists():
        return 0
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return 0
    parsed = _parse_lines(text.splitlines())
    count = 0
    for k, v in parsed.items():
        if os.environ.get(k) is None:
            os.environ[k] = v
            count += 1
    return count


if __name__ == "__main__":
    n = load_dotenv()
    print(f"Loaded {n} variables from .env (if present)")

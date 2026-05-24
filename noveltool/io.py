from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import to_dict


def ensure_dir(path: str | Path) -> Path:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def write_text(path: str | Path, text: str) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


def write_json(path: str | Path, value: Any) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(
        json.dumps(to_dict(value), ensure_ascii=False, indent=2),
        encoding="utf-8",
        newline="\n",
    )
    return target


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


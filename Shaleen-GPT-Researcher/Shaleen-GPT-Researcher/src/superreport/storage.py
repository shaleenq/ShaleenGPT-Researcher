from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

@dataclass
class RunStore:
    run_dir: Path

    def __post_init__(self) -> None:
        self.run_dir.mkdir(parents=True, exist_ok=True)

    def write_json(self, name: str, data: Any) -> None:
        (self.run_dir / name).write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    def read_json(self, name: str) -> Any | None:
        p = self.run_dir / name
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def write_text(self, name: str, text: str) -> None:
        (self.run_dir / name).write_text(text, encoding="utf-8")

    def read_text(self, name: str) -> str | None:
        p = self.run_dir / name
        return p.read_text(encoding="utf-8") if p.exists() else None

import json
from datetime import datetime
from pathlib import Path
from typing import Any

class JsonLogWriter:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]\n", encoding="utf-8")

    def write(self, service: str, attempt: int, status: str, **fields: Any) -> None:
        try:
            entries = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            entries = []
        entry = {
            "timestamp": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "service": service,
            "attempt": attempt,
            "status": status,
            **fields,
        }
        entries.append(entry)
        self.path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(entry, ensure_ascii=False))

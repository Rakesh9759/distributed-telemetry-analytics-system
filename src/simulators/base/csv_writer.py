import csv
import json
import threading
from pathlib import Path
from typing import Any, Dict, List


class CSVWriter:
    def __init__(self, filepath: Path, fieldnames: List[str]) -> None:
        self.filepath = filepath
        self.fieldnames = fieldnames
        self.lock = threading.Lock()
        self._ensure_header()

    def _ensure_header(self) -> None:
        if not self.filepath.exists():
            with self.filepath.open("w", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=self.fieldnames, extrasaction="ignore").writeheader()

    def write_row(self, row: Dict[str, Any]) -> None:
        normalized: Dict[str, Any] = {}
        for k in self.fieldnames:
            value = row.get(k)
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            normalized[k] = value

        with self.lock:
            with self.filepath.open("a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.fieldnames, extrasaction="ignore")
                writer.writerow(normalized)

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class Phrase:
    index: int
    start_ms: int
    end_ms: int
    auto_start_ms: int
    auto_end_ms: int
    transcription: Optional[str] = None
    transcription_done: bool = False
    status: str = "pending"  # "pending" | "exported" | "skipped"
    export_filename: Optional[str] = None


@dataclass
class AppState:
    input_file: str
    current_index: int
    phrases: list[Phrase]
    detection_done: bool
    detection_params: dict
    language: Optional[str] = None
    last_saved: str = ""

    def save(self, state_path: Path) -> None:
        self.last_saved = datetime.now().isoformat(timespec="seconds")
        data = {
            "version": 1,
            "input_file": self.input_file,
            "current_index": self.current_index,
            "detection_params": self.detection_params,
            "language": self.language,
            "last_saved": self.last_saved,
            "detection_done": self.detection_done,
            "phrases": [asdict(p) for p in self.phrases],
        }
        tmp = state_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, state_path)

    @staticmethod
    def load(state_path: Path) -> AppState:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        phrases = [Phrase(**p) for p in data["phrases"]]
        return AppState(
            input_file=data["input_file"],
            current_index=data["current_index"],
            phrases=phrases,
            detection_done=data.get("detection_done", True),
            detection_params=data["detection_params"],
            language=data.get("language"),
            last_saved=data.get("last_saved", ""),
        )


def state_path_for(input_file: str | Path, workdir: Path) -> Path:
    stem = Path(input_file).stem
    return workdir / (stem + ".state.json")

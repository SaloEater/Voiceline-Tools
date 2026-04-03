"""VA Mapping state — tracks progress through output files."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class VAMappingState:
    output_dir: str         # absolute path to the scanned output subfolder
    current_index: int
    files: list[str]        # ordered WAV filenames from output_dir (fixed at creation)
    skipped: list[str]          # filenames the user pressed S on
    mappings: dict = field(default_factory=dict)                    # filename → destination path
    recent_destinations: list[str] = field(default_factory=list)   # up to 5, most-recent first
    custom_folders: list[dict] = field(default_factory=list)        # persisted custom tree nodes
    last_saved: str = ""

    def status(self, filename: str) -> str:
        if filename in self.skipped:
            return "skipped"
        if filename in self.mappings:
            return "mapped"
        return "pending"

    def save(self, state_path: Path) -> None:
        self.last_saved = datetime.now().isoformat(timespec="seconds")
        data = {
            "version": 1,
            "output_dir": self.output_dir,
            "current_index": self.current_index,
            "files": self.files,
            "skipped": self.skipped,
            "mappings": self.mappings,
            "recent_destinations": self.recent_destinations,
            "custom_folders": self.custom_folders,
            "last_saved": self.last_saved,
        }
        tmp = state_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, state_path)

    @staticmethod
    def load(state_path: Path) -> VAMappingState:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        return VAMappingState(
            output_dir=data["output_dir"],
            current_index=data["current_index"],
            files=data["files"],
            skipped=data.get("skipped", []),
            mappings=data.get("mappings", {}),
            recent_destinations=data.get("recent_destinations", []),
            custom_folders=data.get("custom_folders", []),
            last_saved=data.get("last_saved", ""),
        )


def mapping_state_path(output_subdir: Path, workdir: Path) -> Path:
    return workdir / (output_subdir.name + ".mapping_state.json")

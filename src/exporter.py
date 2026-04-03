"""Export phrase slices to WAV files."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from pydub import AudioSegment

from state import Phrase

_ILLEGAL_CHARS = re.compile(r'[\\/:*?"<>|]')


def sanitize_filename(name: str) -> str:
    name = _ILLEGAL_CHARS.sub("_", name).strip()
    # Collapse multiple spaces/underscores
    name = re.sub(r"[\s_]+", " ", name).strip()
    return name or "phrase"


def unique_path(output_dir: Path, stem: str, suffix: str = ".wav") -> Path:
    candidate = output_dir / (stem + suffix)
    if not candidate.exists():
        return candidate
    i = 1
    while True:
        candidate = output_dir / f"{stem}_{i}{suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def _phrase_hash(phrase: Phrase) -> str:
    """5-character hex hash derived from phrase identity (deterministic)."""
    key = f"{phrase.index}:{phrase.auto_start_ms}:{phrase.auto_end_ms}"
    return hashlib.md5(key.encode()).hexdigest()[:5]


def export_phrase(audio: AudioSegment, phrase: Phrase, name: str, output_dir: Path = Path("output")) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    h = _phrase_hash(phrase)
    stem = f"{sanitize_filename(name)}_{h}"
    path = unique_path(output_dir, stem)

    slice_ = audio[phrase.start_ms : phrase.end_ms]
    slice_.export(str(path), format="wav")
    return path

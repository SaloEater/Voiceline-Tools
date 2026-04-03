"""Silence-based phrase detection."""
from __future__ import annotations

import io
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from pydub import AudioSegment
from pydub.silence import detect_nonsilent


def detect_phrases(
    audio: AudioSegment,
    silence_thresh_db: int = -40,
    min_silence_len_ms: int = 400,
    pad_ms: int = 50,
    seek_step_ms: int = 10,
    min_phrase_ms: int = 300,
    merge_gap_ms: int = 200,
) -> list[tuple[int, int]]:
    """Return list of (start_ms, end_ms) for each detected phrase."""
    ranges = detect_nonsilent(
        audio,
        min_silence_len=min_silence_len_ms,
        silence_thresh=silence_thresh_db,
        seek_step=seek_step_ms,
    )

    if not ranges:
        return []

    total_ms = len(audio)

    # Add padding
    padded = [
        (max(0, start - pad_ms), min(total_ms, end + pad_ms))
        for start, end in ranges
    ]

    # Merge ranges that are too close after padding
    merged: list[tuple[int, int]] = [padded[0]]
    for start, end in padded[1:]:
        prev_start, prev_end = merged[-1]
        if start - prev_end <= merge_gap_ms:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))

    # Filter short noise
    filtered = [(s, e) for s, e in merged if e - s >= min_phrase_ms]

    return filtered


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python detector.py <audio_file>")
        sys.exit(1)

    path = sys.argv[1]
    print(f"Loading {path}...")
    audio = AudioSegment.from_file(path)
    print(f"Duration: {len(audio) / 1000:.1f}s, detecting phrases...")

    phrases = detect_phrases(audio)
    print(f"Found {len(phrases)} phrases:")
    for i, (start, end) in enumerate(phrases):
        s = start / 1000
        e = end / 1000
        print(f"  [{i:4d}] {s:8.3f}s – {e:8.3f}s  (dur: {e - s:.3f}s)")

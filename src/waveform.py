"""ASCII waveform rendering for boundary visualization."""
from __future__ import annotations

import numpy as np
from pydub import AudioSegment

_BLOCKS = " ▁▂▃▄▅▆▇█"
_BOUNDARY = "┃"
_WINDOW_MS = 50


def _to_mono_float(segment: AudioSegment) -> np.ndarray:
    samples = np.array(segment.get_array_of_samples(), dtype=np.float32)
    if segment.channels == 2:
        samples = samples.reshape(-1, 2).mean(axis=1)
    return samples


def _samples_to_wave(samples: np.ndarray, n_cols: int, global_max: float) -> str:
    if n_cols == 0:
        return ""
    if len(samples) == 0:
        return " " * n_cols

    buckets = np.array_split(np.abs(samples), n_cols)
    peaks = np.array([float(b.max()) if len(b) > 0 else 0.0 for b in buckets])

    if global_max > 0:
        peaks = peaks / global_max

    n = len(_BLOCKS) - 1
    return "".join(_BLOCKS[min(int(p * n + 0.5), n)] for p in peaks)


def draw_boundary(
    audio: AudioSegment,
    boundary_ms: int,
    half_width: int = 40,
) -> str:
    """
    Return a single waveform line showing `_WINDOW_MS` ms on each side
    of `boundary_ms`, with a centre marker.

    half_width: number of characters on each side of the boundary marker.
    """
    left_start  = max(0, boundary_ms - _WINDOW_MS)
    right_end   = min(len(audio), boundary_ms + _WINDOW_MS)

    left_seg  = audio[left_start:boundary_ms]
    right_seg = audio[boundary_ms:right_end]

    left_samples  = _to_mono_float(left_seg)
    right_samples = _to_mono_float(right_seg)

    all_samples = np.concatenate([left_samples, right_samples])
    global_max = float(np.abs(all_samples).max()) if len(all_samples) > 0 else 1.0

    # Scale column counts to actual audio available (handles file edges)
    left_ms  = boundary_ms - left_start
    right_ms = right_end   - boundary_ms

    left_cols  = max(1, round(half_width * left_ms  / _WINDOW_MS))
    right_cols = max(1, round(half_width * right_ms / _WINDOW_MS))

    left_wave  = _samples_to_wave(left_samples,  left_cols,  global_max)
    right_wave = _samples_to_wave(right_samples, right_cols, global_max)

    return left_wave + _BOUNDARY + right_wave


def render_boundaries(
    audio: AudioSegment,
    start_ms: int,
    end_ms: int,
    half_width: int = 40,
) -> tuple[str, str]:
    """Return (start_line, end_line) waveform strings."""
    return (
        draw_boundary(audio, start_ms, half_width),
        draw_boundary(audio, end_ms,   half_width),
    )

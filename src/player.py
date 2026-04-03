"""Audio playback via sounddevice."""
from __future__ import annotations

import numpy as np
import sounddevice as sd
from pydub import AudioSegment


def _segment_to_numpy(segment: AudioSegment) -> tuple[np.ndarray, int]:
    """Convert a pydub AudioSegment to a float32 numpy array and sample rate."""
    samples = np.array(segment.get_array_of_samples(), dtype=np.float32)
    samples /= float(1 << (8 * segment.sample_width - 1))  # normalize to [-1, 1]
    if segment.channels == 2:
        samples = samples.reshape(-1, 2)
    return samples, segment.frame_rate


class Player:
    def __init__(self) -> None:
        self._playing = False

    def play_segment(self, audio: AudioSegment, start_ms: int, end_ms: int) -> None:
        self.stop()
        slice_ = audio[start_ms:end_ms]
        samples, samplerate = _segment_to_numpy(slice_)
        self._playing = True
        sd.play(samples, samplerate=samplerate)

    def stop(self) -> None:
        sd.stop()
        self._playing = False

    def is_playing(self) -> bool:
        # sounddevice sets stream to inactive when playback finishes
        try:
            stream = sd.get_stream()
            active = stream.active
            if not active:
                self._playing = False
            return active
        except Exception:
            self._playing = False
            return False

    def wait(self) -> None:
        sd.wait()
        self._playing = False

"""Whisper STT integration with background prefetch."""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import numpy as np
from pydub import AudioSegment

from state import Phrase

_WHISPER_SR = 16000  # Whisper requires 16kHz


def _segment_to_whisper_array(segment: AudioSegment) -> np.ndarray:
    """Convert pydub segment to float32 mono 16kHz array for Whisper."""
    segment = segment.set_frame_rate(_WHISPER_SR).set_channels(1)
    samples = np.array(segment.get_array_of_samples(), dtype=np.float32)
    samples /= float(1 << (8 * segment.sample_width - 1))
    return samples


class Transcriber:
    def __init__(self, model_name: str = "small", language: Optional[str] = None) -> None:
        self.language = language
        self._model = None
        self._model_name = model_name
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._pending: set[int] = set()

    def _load_model(self):
        if self._model is None:
            import ssl
            import whisper  # lazy import so startup is fast if whisper not yet installed
            _orig = ssl._create_default_https_context
            ssl._create_default_https_context = ssl._create_unverified_context
            try:
                self._model = whisper.load_model(self._model_name)
            finally:
                ssl._create_default_https_context = _orig

    def _transcribe(self, phrase: Phrase, audio: AudioSegment) -> None:
        try:
            with self._lock:
                self._load_model()
                slice_ = audio[phrase.start_ms : phrase.end_ms]
                samples = _segment_to_whisper_array(slice_)
                result = self._model.transcribe(
                    samples,
                    language=self.language,
                    fp16=False,
                )
            phrase.transcription = result["text"].strip()
        except Exception as e:
            phrase.transcription = f"[error: {e}]"
        finally:
            phrase.transcription_done = True
            self._pending.discard(phrase.index)

    def prefetch(self, phrases: list[Phrase], start_index: int, audio: AudioSegment, count: int = 5) -> None:
        """Kick off background transcription for up to `count` phrases ahead."""
        for phrase in phrases[start_index : start_index + count]:
            if phrase.index not in self._pending and not phrase.transcription_done:
                self._pending.add(phrase.index)
                self._executor.submit(self._transcribe, phrase, audio)

    def retranscribe(self, phrase: Phrase, audio: AudioSegment) -> None:
        """Synchronously re-transcribe a single phrase (blocks)."""
        phrase.transcription_done = False
        phrase.transcription = None
        self._transcribe(phrase, audio)

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False)

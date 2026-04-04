"""Interactive TUI editing loop."""
from __future__ import annotations

import io
import sys
from pathlib import Path

try:
    if (
        hasattr(sys.stdout, "buffer")
        and not sys.stdout.closed
        and getattr(sys.stdout, "encoding", "utf-8").lower() != "utf-8"
    ):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if (
        hasattr(sys.stderr, "buffer")
        and not sys.stderr.closed
        and getattr(sys.stderr, "encoding", "utf-8").lower() != "utf-8"
    ):
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass
from typing import Optional

from prompt_toolkit import prompt as pt_prompt
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.input import create_input
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from pydub import AudioSegment

from exporter import export_phrase
from i18n import t, t_status
from player import Player
from state import AppState, Phrase
from transcriber import Transcriber
from waveform import render_boundaries


def _fmt_ms(ms: int) -> str:
    total_s = ms / 1000
    h = int(total_s // 3600)
    m = int((total_s % 3600) // 60)
    s = total_s % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def _parse_mmss(text: str) -> Optional[int]:
    """Parse MM:SS or HH:MM:SS into milliseconds. Returns None on failure."""
    text = text.strip()
    parts = text.split(":")
    try:
        if len(parts) == 2:
            total_s = int(parts[0]) * 60 + float(parts[1])
        elif len(parts) == 3:
            total_s = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        else:
            return None
        return int(total_s * 1000)
    except ValueError:
        return None


def _clear_screen() -> None:
    # Move cursor to top-left and erase to end of screen — no subprocess, no flash
    sys.stdout.write("\033[H\033[J")
    sys.stdout.flush()


def _render(state: AppState, phrase: Phrase, selected: str, playing: bool, audio: "AudioSegment") -> None:
    _clear_screen()
    total = len(state.phrases)
    dur = (phrase.end_ms - phrase.start_ms) / 1000

    play_indicator = t("playing") if playing else ""

    sep = "─" * 55
    print(sep)
    print(t("phrase_header", idx=phrase.index + 1, total=total, status=t_status(phrase.status), play=play_indicator))
    print(sep)

    start_marker = " ◀" if selected == "start" else "  "
    end_marker   = " ◀" if selected == "end"   else "  "
    print(t("start_label", time=_fmt_ms(phrase.start_ms), marker=start_marker))

    start_wave, end_wave = render_boundaries(audio, phrase.start_ms, phrase.end_ms)
    print(f"  {start_wave}")

    print(t("end_label", time=_fmt_ms(phrase.end_ms), marker=end_marker, dur=dur))
    print(f"  {end_wave}")

    if phrase.transcription_done:
        text = phrase.transcription or t("transcription_empty")
    elif phrase.transcription is None:
        text = t("transcribing")
    else:
        text = phrase.transcription

    print(t("text_label", text=text))
    if phrase.export_filename:
        print(t("file_label", filename=phrase.export_filename))
    print(sep)
    print(t("help_playback_replace" if phrase.export_filename else "help_playback"))
    print(t("help_boundary"))
    print(t("help_adjust"))
    print(t("help_misc"))
    print(sep)


def _find_nearest_phrase(phrases: list[Phrase], target_ms: int) -> int:
    """Return index of the phrase whose start is closest to target_ms."""
    best = 0
    best_dist = abs(phrases[0].start_ms - target_ms)
    for i, p in enumerate(phrases[1:], 1):
        d = abs(p.start_ms - target_ms)
        if d < best_dist:
            best_dist = d
            best = i
    return best


def run_editor(
    state: AppState,
    audio: AudioSegment,
    state_path: Path,
    transcriber: Optional[Transcriber],
    output_dir: Path = Path("output"),
) -> None:
    player = Player()
    selected = "start"  # which boundary is active

    # Kick off background transcription for upcoming phrases
    if transcriber:
        transcriber.prefetch(state.phrases, state.current_index, audio)

    inp = create_input()

    def _current() -> Phrase:
        return state.phrases[state.current_index]

    def _advance() -> None:
        """Move to the next pending phrase."""
        total = len(state.phrases)
        nxt = state.current_index + 1
        while nxt < total and state.phrases[nxt].status != "pending":
            nxt += 1
        state.current_index = min(nxt, total - 1)
        state.save(state_path)
        if transcriber:
            transcriber.prefetch(state.phrases, state.current_index, audio)

    needs_render = True
    with inp.raw_mode():
        while True:
            if needs_render:
                phrase = _current()
                _render(state, phrase, selected, player.is_playing(), audio)
                needs_render = False

            keys = inp.read_keys()
            if not keys:
                continue
            needs_render = True
            for key_press in keys:
                k = key_press.key

                # --- Playback ---
                if k == " ":
                    if player.is_playing():
                        player.stop()
                    else:
                        player.play_segment(audio, phrase.start_ms, phrase.end_ms)

                # --- Move selected boundary ---
                elif k == Keys.Left:
                    if selected == "start":
                        phrase.start_ms = max(0, phrase.start_ms - 100)
                    else:
                        phrase.end_ms = max(phrase.start_ms + 10, phrase.end_ms - 100)
                elif k == Keys.Right:
                    if selected == "start":
                        phrase.start_ms = min(phrase.end_ms - 10, phrase.start_ms + 100)
                    else:
                        phrase.end_ms = min(len(audio), phrase.end_ms + 100)
                elif k == ",":
                    if selected == "start":
                        phrase.start_ms = max(0, phrase.start_ms - 10)
                    else:
                        phrase.end_ms = max(phrase.start_ms + 10, phrase.end_ms - 10)
                elif k == ".":
                    if selected == "start":
                        phrase.start_ms = min(phrase.end_ms - 10, phrase.start_ms + 10)
                    else:
                        phrase.end_ms = min(len(audio), phrase.end_ms + 10)

                # --- Toggle boundary selection ---
                elif k == Keys.Up or k == Keys.Down:
                    selected = "end" if selected == "start" else "start"

                # --- Reset ---
                elif k in ("r", "R"):
                    phrase.start_ms = phrase.auto_start_ms
                    phrase.end_ms = phrase.auto_end_ms

                # --- Re-transcribe ---
                elif k in ("t", "T"):
                    player.stop()
                    if transcriber:
                        print(t("transcribing_msg"))
                        transcriber.retranscribe(phrase, audio)
                    else:
                        print(t("whisper_unavailable"))

                # --- Export ---
                elif k in ("e", "E"):
                    player.stop()
                    if phrase.export_filename:
                        suggested = Path(phrase.export_filename).stem[:-6]  # strip trailing _XXXXX hash
                    else:
                        suggested = phrase.transcription or f"phrase_{phrase.index + 1:04d}"
                    print()
                    _kb = KeyBindings()

                    @_kb.add("C")
                    def _clear(event):
                        event.app.current_buffer.reset()

                    try:
                        name = pt_prompt(t("filename_prompt"), default=suggested, key_bindings=_kb)
                    except (KeyboardInterrupt, EOFError):
                        break
                    if name.strip():
                        if phrase.export_filename:
                            (output_dir / phrase.export_filename).unlink(missing_ok=True)
                        out_path = export_phrase(audio, phrase, name.strip(), output_dir)
                        phrase.status = "exported"
                        phrase.export_filename = out_path.name
                        print(t("exported_msg", path=out_path))
                        state.save(state_path)
                        _advance()

                # --- Skip ---
                elif k in ("s", "S"):
                    player.stop()
                    phrase.status = "skipped"
                    state.save(state_path)
                    _advance()

                # --- Previous (browse without action) ---
                elif k in ("p", "P"):
                    player.stop()
                    prv = state.current_index - 1
                    if prv >= 0:
                        state.current_index = prv

                # --- Next (browse without action) ---
                elif k in ("n", "N"):
                    player.stop()
                    nxt = state.current_index + 1
                    if nxt < len(state.phrases):
                        state.current_index = nxt

                # --- Jump to timestamp ---
                elif k in ("j", "J"):
                    player.stop()
                    print()
                    try:
                        raw = pt_prompt(t("jump_prompt"))
                    except (KeyboardInterrupt, EOFError):
                        break
                    target_ms = _parse_mmss(raw)
                    if target_ms is not None:
                        idx = _find_nearest_phrase(state.phrases, target_ms)
                        state.current_index = idx
                    else:
                        print(t("invalid_time"))
                        import time; time.sleep(1)

                # --- Quit ---
                elif k in ("q", "Q", Keys.ControlC, Keys.ControlD):
                    player.stop()
                    state.save(state_path)
                    print(t("state_saved"))
                    return

                break  # process only first key per render cycle

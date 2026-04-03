"""Entry point for the Split Voicelines CLI tool."""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

# Ensure UTF-8 I/O on Windows consoles (handles Cyrillic filenames/text)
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

from pydub import AudioSegment

from detector import detect_phrases
from state import AppState, Phrase, state_path_for

AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aiff"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Semi-automatically split a long audio recording into phrase WAVs."
    )
    parser.add_argument(
        "workdir", nargs="?", default=None,
        help="Working directory containing input/ folder (default: current directory)",
    )
    parser.add_argument(
        "--workdir", dest="workdir_flag", default=None, metavar="DIR",
        help="Same as the positional workdir argument",
    )
    parser.add_argument("--silence-thresh", type=int, default=-40,
                        help="Silence threshold in dBFS (default: -40)")
    parser.add_argument("--min-silence", type=int, default=400,
                        help="Minimum silence duration in ms to count as a gap (default: 400)")
    parser.add_argument("--pad", type=int, default=50,
                        help="Padding in ms to add around each phrase (default: 50)")
    parser.add_argument("--language", type=str, default=None,
                        help="Language code for Whisper STT, e.g. 'ru' or 'en'. "
                             "Omit to auto-detect per phrase.")
    parser.add_argument("--model", type=str, default="small",
                        help="Whisper model size: tiny/base/small/medium/large (default: small)")
    parser.add_argument("--no-transcribe", action="store_true",
                        help="Disable Whisper STT (faster startup, no auto-naming)")
    return parser.parse_args()


def pick_input_file(input_dir: Path) -> Path:
    """List audio files in input_dir and let the user pick one."""
    files = sorted(
        f for f in input_dir.iterdir()
        if f.is_file() and f.suffix.lower() in AUDIO_EXTENSIONS
    )
    if not files:
        print(f"No audio files found in {input_dir}")
        sys.exit(1)
    if len(files) == 1:
        print(f"  Found: {files[0].name}")
        return files[0]

    print("  Available files:")
    for i, f in enumerate(files, 1):
        size_mb = f.stat().st_size / 1_048_576
        print(f"  [{i}] {f.name}  ({size_mb:.1f} MB)")

    while True:
        raw = input("  Pick a file [1]: ").strip()
        if raw == "":
            return files[0]
        if raw.isdigit() and 1 <= int(raw) <= len(files):
            return files[int(raw) - 1]
        print(f"  Enter a number between 1 and {len(files)}.")


def pick_mode() -> str:
    """Ask the user which mode to run and return the choice."""
    print("Select mode:")
    print("  [1] Split Voicelines")
    print("  [2] VA Mapping")
    while True:
        raw = input("  Choice [1]: ").strip()
        if raw in ("", "1"):
            return "split"
        if raw == "2":
            return "va_mapping"
        print("  Enter 1 or 2.")


def main() -> None:
    args = parse_args()

    mode = pick_mode()
    print()

    if mode == "va_mapping":
        print("VA Mapping — coming soon.")
        return

    workdir = Path(args.workdir_flag or args.workdir or ".").resolve()
    if not workdir.is_dir():
        print(f"Error: directory not found: {workdir}")
        sys.exit(1)

    input_dir  = workdir / "input"

    if not input_dir.is_dir():
        print(f"Error: input/ folder not found inside {workdir}")
        sys.exit(1)

    print(f"Working directory: {workdir}")
    input_path = pick_input_file(input_dir)
    print(f"  Using: {input_path.name}")

    output_dir = workdir / "output" / input_path.stem
    state_path = state_path_for(input_path, workdir)
    detection_params = {
        "silence_thresh_db": args.silence_thresh,
        "min_silence_len_ms": args.min_silence,
        "pad_ms": args.pad,
        "seek_step_ms": 10,
    }

    # Load or create state
    if state_path.exists():
        print(f"Resuming from {state_path.name} …")
        state = AppState.load(state_path)
        pending = sum(1 for p in state.phrases if p.status == "pending")
        done = len(state.phrases) - pending
        print(f"  {len(state.phrases)} phrases total, {done} done, {pending} pending")
        print(f"  Resuming at phrase {state.current_index + 1}")
        print(f"  Last saved: {state.last_saved}")
    else:
        print(f"Loading {input_path.name} …")
        audio_for_detect = AudioSegment.from_file(str(input_path))
        print(f"  Duration: {len(audio_for_detect) / 1000:.1f}s")
        print("Detecting phrases …")
        ranges = detect_phrases(
            audio_for_detect,
            silence_thresh_db=args.silence_thresh,
            min_silence_len_ms=args.min_silence,
            pad_ms=args.pad,
            seek_step_ms=10,
        )
        print(f"  Found {len(ranges)} phrases")

        phrases = [
            Phrase(
                index=i,
                start_ms=start,
                end_ms=end,
                auto_start_ms=start,
                auto_end_ms=end,
            )
            for i, (start, end) in enumerate(ranges)
        ]

        state = AppState(
            input_file=str(input_path),
            current_index=0,
            phrases=phrases,
            detection_done=True,
            detection_params=detection_params,
            language=args.language,
        )
        state.save(state_path)

    # Load full audio into memory
    print("Loading audio into memory …")
    audio = AudioSegment.from_file(str(input_path))

    # Init transcriber
    transcriber = None
    if not args.no_transcribe:
        try:
            print(f"Loading Whisper model '{args.model}' …")
            from transcriber import Transcriber
            transcriber = Transcriber(model_name=args.model, language=args.language)
            transcriber._load_model()
            print("  Whisper ready.")
        except ImportError:
            print("  openai-whisper not installed — transcription disabled.")
        except Exception as e:
            print(f"  Whisper failed to load ({e}) — transcription disabled.")

    print()
    from editor import run_editor
    run_editor(state, audio, state_path, transcriber, output_dir)

    if transcriber:
        transcriber.shutdown()


if __name__ == "__main__":
    main()

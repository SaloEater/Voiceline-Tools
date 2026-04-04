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
from i18n import t, set_language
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
        print(t("no_audio_files", path=input_dir))
        sys.exit(1)
    if len(files) == 1:
        print(t("using_file", name=files[0].name))
        return files[0]

    print(t("available_files"))
    for i, f in enumerate(files, 1):
        size_mb = f.stat().st_size / 1_048_576
        print(f"  [{i}] {f.name}  ({size_mb:.1f} MB)")

    while True:
        raw = input(t("pick_file_prompt")).strip()
        if raw == "":
            return files[0]
        if raw.isdigit() and 1 <= int(raw) <= len(files):
            return files[int(raw) - 1]
        print(t("enter_num", n=len(files)))


def _pick_output_subdir(workdir: Path) -> Path:
    """List subfolders under workdir/output/ and let the user pick one."""
    output_root = workdir / "output"
    if not output_root.is_dir():
        print(t("no_output_folder", path=workdir))
        raise SystemExit(1)
    dirs = sorted(d for d in output_root.iterdir() if d.is_dir())
    if not dirs:
        print(t("no_subfolders", path=output_root))
        raise SystemExit(1)
    if len(dirs) == 1:
        print(t("using_dir", name=dirs[0].name))
        return dirs[0]
    print(t("available_folders"))
    for i, d in enumerate(dirs, 1):
        n = sum(1 for f in d.iterdir() if f.suffix.lower() == ".wav")
        print(f"  [{i}] {d.name}/  ({n} WAV files)")
    while True:
        raw = input(t("pick_folder_prompt")).strip()
        if raw in ("", "1"):
            return dirs[0]
        if raw.isdigit() and 1 <= int(raw) <= len(dirs):
            return dirs[int(raw) - 1]
        print(t("enter_num", n=len(dirs)))


def _pick_mapping_state(workdir: Path):
    """List .mapping_state.json files in workdir and let user pick one."""
    from va_mapping import VAMappingState
    files = sorted(workdir.glob("*.mapping_state.json"))
    if not files:
        print(t("no_state_files", path=workdir))
        raise SystemExit(1)
    if len(files) == 1:
        print(t("using_state", name=files[0].name))
        return VAMappingState.load(files[0])
    print(t("available_states"))
    for i, f in enumerate(files, 1):
        print(f"  [{i}] {f.name}")
    while True:
        raw = input(t("pick_state_prompt")).strip()
        if raw in ("", "1"):
            return VAMappingState.load(files[0])
        if raw.isdigit() and 1 <= int(raw) <= len(files):
            return VAMappingState.load(files[int(raw) - 1])
        print(t("enter_num", n=len(files)))


def _run_va_mapping(args) -> None:
    import shutil
    from tree_parser import parse_reactions, apply_custom_folders
    from va_mapping import VAMappingState, mapping_state_path
    from va_mapping_editor import run_editor as run_mapping_editor

    _base = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).parent
    reactions_md = _base / "available_reactions.md"

    workdir = Path(args.workdir_flag or args.workdir or ".").resolve()
    if not workdir.is_dir():
        print(t("error_dir_not_found", path=workdir))
        raise SystemExit(1)

    print(t("va_mapping_header"))
    print(t("va_map_files"))
    print(t("va_export_files"))
    while True:
        raw = input(t("choice_prompt")).strip()
        if raw in ("", "1"):
            va_action = "map"
            break
        if raw == "2":
            va_action = "export"
            break
        print(t("enter_1_or_2"))

    print()

    if va_action == "map":
        print(t("working_dir", path=workdir))
        output_subdir = _pick_output_subdir(workdir)
        state_path = mapping_state_path(output_subdir, workdir)

        if state_path.exists():
            print(t("resuming_from", name=state_path.name))
            state = VAMappingState.load(state_path)
            pending = sum(1 for f in state.files if state.status(f) == "pending")
            print(t("files_total_pending", total=len(state.files), pending=pending))
            print(t("resuming_at_file", idx=state.current_index + 1))
        else:
            wav_files = sorted(
                f.name for f in output_subdir.iterdir()
                if f.suffix.lower() == ".wav"
            )
            if not wav_files:
                print(t("no_wav_files", path=output_subdir))
                raise SystemExit(1)
            print(t("found_wav", n=len(wav_files)))
            state = VAMappingState(
                output_dir=str(output_subdir),
                current_index=0,
                files=wav_files,
                skipped=[],
            )
            state.save(state_path)

        print(t("parsing_tree"))
        roots = parse_reactions(reactions_md)
        apply_custom_folders(roots, state.custom_folders)
        print()
        run_mapping_editor(state, state_path, roots, workdir)

    else:  # export
        print(t("working_dir", path=workdir))
        state = _pick_mapping_state(workdir)
        if not state.mappings:
            print(t("no_mappings"))
            return

        output_subdir = Path(state.output_dir)
        copied = 0
        for filename, dest_path in state.mappings.items():
            src = output_subdir / filename
            if not src.exists():
                print(t("warning_source", path=src))
                continue
            dst_dir = workdir / "mappings" / "sounds" / dest_path
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst_dir / filename)
            copied += 1

        print(t("exported_n_files", n=copied))


def _pick_language() -> None:
    """Show bilingual language prompt and set the active language."""
    print("Select language / Выберите язык:")
    print("  [1] English")
    print("  [2] Русский")
    while True:
        raw = input("  Choice [1] / Выбор [1]: ").strip()
        if raw in ("", "1"):
            set_language("en")
            return
        if raw == "2":
            set_language("ru")
            return
        print("  1 / 2")


def pick_mode() -> str:
    """Ask the user which mode to run and return the choice."""
    print(t("select_mode"))
    print(t("mode_split"))
    print(t("mode_va_mapping"))
    while True:
        raw = input(t("choice_prompt")).strip()
        if raw in ("", "1"):
            return "split"
        if raw == "2":
            return "va_mapping"
        print(t("enter_1_or_2"))


def main() -> None:
    args = parse_args()
    _pick_language()
    print()

    mode = pick_mode()
    print()

    if mode == "va_mapping":
        _run_va_mapping(args)
        return

    workdir = Path(args.workdir_flag or args.workdir or ".").resolve()
    if not workdir.is_dir():
        print(t("error_dir_not_found", path=workdir))
        sys.exit(1)

    input_dir  = workdir / "input"

    if not input_dir.is_dir():
        print(t("error_input_missing", path=workdir))
        sys.exit(1)

    print(t("working_dir", path=workdir))
    input_path = pick_input_file(input_dir)
    print(t("using_file", name=input_path.name))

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
        print(t("resuming_from", name=state_path.name))
        state = AppState.load(state_path)
        pending = sum(1 for p in state.phrases if p.status == "pending")
        done = len(state.phrases) - pending
        print(t("phrases_total", total=len(state.phrases), done=done, pending=pending))
        print(t("resuming_at_phrase", idx=state.current_index + 1))
        print(t("last_saved", time=state.last_saved))
    else:
        print(t("loading_file", name=input_path.name))
        audio_for_detect = AudioSegment.from_file(str(input_path))
        print(t("duration", dur=len(audio_for_detect) / 1000))
        print(t("detecting_phrases"))
        ranges = detect_phrases(
            audio_for_detect,
            silence_thresh_db=args.silence_thresh,
            min_silence_len_ms=args.min_silence,
            pad_ms=args.pad,
            seek_step_ms=10,
        )
        print(t("found_phrases", n=len(ranges)))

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
    print(t("loading_audio"))
    audio = AudioSegment.from_file(str(input_path))

    # Init transcriber
    transcriber = None
    if not args.no_transcribe:
        try:
            print(t("loading_whisper", model=args.model))
            from transcriber import Transcriber
            transcriber = Transcriber(model_name=args.model, language=args.language)
            transcriber._load_model()
            print(t("whisper_ready"))
        except ImportError:
            print(t("whisper_not_installed"))
        except Exception as e:
            print(t("whisper_load_failed", e=e))

    print()
    from editor import run_editor
    run_editor(state, audio, state_path, transcriber, output_dir)

    if transcriber:
        transcriber.shutdown()


if __name__ == "__main__":
    main()

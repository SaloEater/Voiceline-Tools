"""Split-screen TUI for VA Mapping."""
from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Optional

try:
    if (
        hasattr(sys.stdout, "buffer")
        and not sys.stdout.closed
        and getattr(sys.stdout, "encoding", "utf-8").lower() != "utf-8"
    ):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

from prompt_toolkit import prompt as pt_prompt
from prompt_toolkit.input import create_input
from prompt_toolkit.keys import Keys
from pydub import AudioSegment

from player import Player
from tree_parser import TreeNode, flat_visible
from va_mapping import VAMappingState

_LEFT_W = 30   # characters for left panel content
_SEP = "│"


def _clear() -> None:
    sys.stdout.write("\033[H\033[J")
    sys.stdout.flush()


def _pad(s: str, width: int) -> str:
    """Truncate or pad string to exactly `width` chars."""
    if len(s) > width:
        return s[: width - 1] + "…"
    return s.ljust(width)


def _render_tree_line(node: TreeNode, is_selected: bool, depth: int) -> str:
    indent = "  " * depth
    if node.is_group:
        icon = "▼ " if node.expanded else "▶ "
        marker = " ◀" if is_selected else ""
    elif node.children:
        icon = "▼ " if node.expanded else "▶ "
        marker = " ◀" if is_selected else ""
    else:
        icon = "  "
        marker = " ◀" if is_selected else ""
    return f"{indent}{icon}{node.name}{marker}"


def _build_tree_lines(
    nodes: list[TreeNode],
    visible: list[TreeNode],
    selected_idx: int,
    depth: int = 0,
) -> list[str]:
    lines: list[str] = []
    for node in nodes:
        is_sel = visible[selected_idx] is node if selected_idx < len(visible) else False
        lines.append(_render_tree_line(node, is_sel, depth))
        if node.children and node.expanded:
            lines.extend(_build_tree_lines(node.children, visible, selected_idx, depth + 1))
    return lines


def _render(
    state: VAMappingState,
    filename: str,
    status: str,
    playing: bool,
    duration_s: float,
    roots: list[TreeNode],
    visible: list[TreeNode],
    tree_cursor: int,
    tree_scroll: int,
    right_height: int,
) -> None:
    _clear()
    total = len(state.files)
    idx = state.current_index + 1

    sep_full = "─" * (_LEFT_W + 1 + 3 + 45)
    print(sep_full)
    print(f"  File {idx} / {total}  [{status}]")
    print(sep_full)

    play_ind = "  ▶ PLAYING" if playing else ""
    left_lines = [
        _pad(filename, _LEFT_W),
        _pad(f"{duration_s:.2f}s{play_ind}", _LEFT_W),
        _pad("", _LEFT_W),
        _pad("[SPACE] Play/stop", _LEFT_W),
    ]

    tree_all = _build_tree_lines(roots, visible, tree_cursor)
    tree_visible_slice = tree_all[tree_scroll : tree_scroll + right_height]
    # pad to right_height
    while len(tree_visible_slice) < right_height:
        tree_visible_slice.append("")

    for i in range(right_height):
        left = left_lines[i] if i < len(left_lines) else " " * _LEFT_W
        right = tree_visible_slice[i] if i < len(tree_visible_slice) else ""
        print(f"  {left} {_SEP} {right}")

    print(sep_full)
    if state.recent_destinations:
        for i, dest in enumerate(state.recent_destinations, 1):
            label = dest.split("/")[-1]  # show only leaf name for brevity
            print(f"  [{i}] {label}")
    print("  [C] Create folder   [E] Map to selected   [S] Skip   [Q] Quit")
    print("  [↑ ↓] Navigate tree   [→] Expand   [←] Collapse")
    print(sep_full)


def _jump_to_path(
    roots: list[TreeNode],
    path: str,
    visible: list[TreeNode],
) -> Optional[int]:
    """Expand tree as needed to make `path` visible; return its index in flat_visible, or None."""
    from tree_parser import find_node_by_path
    target = find_node_by_path(roots, path)
    if target is None:
        return None
    # Walk up and expand every ancestor
    def _expand_ancestors(nodes: list[TreeNode], goal: TreeNode) -> bool:
        for node in nodes:
            if node is goal:
                return True
            if _expand_ancestors(node.children, goal):
                node.expanded = True
                return True
        return False
    _expand_ancestors(roots, target)
    refreshed = flat_visible(roots)
    try:
        return refreshed.index(target)
    except ValueError:
        return None


def _find_parent(roots: list[TreeNode], target: TreeNode) -> Optional[TreeNode]:
    """Find the parent of target node in the tree."""
    for node in roots:
        if target in node.children:
            return node
        found = _find_parent(node.children, target)
        if found:
            return found
    return None


def _advance(state: VAMappingState) -> None:
    total = len(state.files)
    nxt = state.current_index + 1
    while nxt < total:
        if state.status(state.files[nxt]) == "pending":
            break
        nxt += 1
    state.current_index = min(nxt, total - 1)


def run_editor(
    state: VAMappingState,
    state_path: Path,
    roots: list[TreeNode],
    workdir: Path,
) -> None:
    output_dir = Path(state.output_dir)
    player = Player()
    right_height = 10

    # Tree cursor state
    visible = flat_visible(roots)
    tree_cursor = 0
    tree_scroll = 0

    inp = create_input()
    needs_render = True

    def _current_file() -> str:
        return state.files[state.current_index]

    def _load_audio(filename: str) -> Optional[AudioSegment]:
        path = output_dir / filename
        if path.exists():
            try:
                return AudioSegment.from_file(str(path))
            except Exception:
                pass
        return None

    audio_cache: dict[str, Optional[AudioSegment]] = {}

    def _get_audio(filename: str) -> Optional[AudioSegment]:
        if filename not in audio_cache:
            audio_cache[filename] = _load_audio(filename)
        return audio_cache[filename]

    def _scroll_to_cursor() -> None:
        nonlocal tree_scroll
        if tree_cursor < tree_scroll:
            tree_scroll = tree_cursor
        elif tree_cursor >= tree_scroll + right_height:
            tree_scroll = tree_cursor - right_height + 1

    with inp.raw_mode():
        while True:
            if needs_render:
                filename = _current_file()
                status = state.status(filename)
                audio = _get_audio(filename)
                dur = len(audio) / 1000.0 if audio else 0.0
                visible = flat_visible(roots)
                if tree_cursor >= len(visible):
                    tree_cursor = max(0, len(visible) - 1)
                _render(
                    state, filename, status, player.is_playing(),
                    dur, roots, visible, tree_cursor, tree_scroll, right_height,
                )
                needs_render = False

            keys = inp.read_keys()
            if not keys:
                continue
            needs_render = True

            for key_press in keys:
                k = key_press.key

                # --- Playback ---
                if k == " ":
                    filename = _current_file()
                    audio = _get_audio(filename)
                    if audio:
                        if player.is_playing():
                            player.stop()
                        else:
                            player.play_segment(audio, 0, len(audio))

                # --- Tree navigation ---
                elif k == Keys.Up:
                    if tree_cursor > 0:
                        tree_cursor -= 1
                        _scroll_to_cursor()

                elif k == Keys.Down:
                    visible = flat_visible(roots)
                    if tree_cursor < len(visible) - 1:
                        tree_cursor += 1
                        _scroll_to_cursor()

                elif k == Keys.Right:
                    visible = flat_visible(roots)
                    if tree_cursor < len(visible):
                        node = visible[tree_cursor]
                        if node.children and not node.expanded:
                            node.expanded = True

                elif k == Keys.Left:
                    visible = flat_visible(roots)
                    if tree_cursor < len(visible):
                        node = visible[tree_cursor]
                        if node.children and node.expanded:
                            node.expanded = False
                        else:
                            parent = _find_parent(roots, node)
                            if parent:
                                parent.expanded = False
                                visible = flat_visible(roots)
                                try:
                                    tree_cursor = visible.index(parent)
                                except ValueError:
                                    tree_cursor = 0
                                _scroll_to_cursor()

                # --- Map to selected ---
                elif k in ("e", "E"):
                    visible = flat_visible(roots)
                    if tree_cursor < len(visible):
                        selected = visible[tree_cursor]
                        if selected.is_group or not selected.path:
                            print("\n  Cannot map to a group — navigate to a subfolder first.")
                            import time; time.sleep(1)
                            break
                        player.stop()
                        filename = _current_file()
                        src = output_dir / filename
                        if not src.exists():
                            print(f"\n  Source file not found: {src}")
                            import time; time.sleep(1.5)
                            break
                        state.mappings[filename] = selected.path
                        # Update recent destinations (unique, most-recent first, max 5)
                        recents = state.recent_destinations
                        if selected.path in recents:
                            recents.remove(selected.path)
                        recents.insert(0, selected.path)
                        state.recent_destinations = recents[:5]
                        state.save(state_path)
                        _advance(state)
                        audio_cache.pop(filename, None)

                # --- Skip ---
                elif k in ("s", "S"):
                    player.stop()
                    filename = _current_file()
                    if filename not in state.skipped:
                        state.skipped.append(filename)
                    _advance(state)
                    state.save(state_path)

                # --- Jump to recent destination ---
                elif k in ("1", "2", "3", "4", "5"):
                    idx = int(k) - 1
                    if idx < len(state.recent_destinations):
                        dest_path = state.recent_destinations[idx]
                        new_cursor = _jump_to_path(roots, dest_path, flat_visible(roots))
                        if new_cursor is not None:
                            tree_cursor = new_cursor
                            visible = flat_visible(roots)
                            _scroll_to_cursor()

                # --- Create folder ---
                elif k in ("c", "C"):
                    player.stop()
                    visible = flat_visible(roots)
                    if tree_cursor < len(visible):
                        selected = visible[tree_cursor]
                        if not selected.is_group and selected.path:
                            print()
                            try:
                                folder_name = pt_prompt("  New folder name: ").strip()
                            except (KeyboardInterrupt, EOFError):
                                break
                            if folder_name:
                                new_node = TreeNode(
                                    name=folder_name,
                                    path=f"{selected.path}/{folder_name}",
                                    description="Custom folder",
                                )
                                selected.children.append(new_node)
                                selected.expanded = True
                                state.custom_folders.append({
                                    "parent_path": selected.path,
                                    "name": folder_name,
                                })
                                state.save(state_path)
                                visible = flat_visible(roots)
                                try:
                                    tree_cursor = visible.index(new_node)
                                    _scroll_to_cursor()
                                except ValueError:
                                    pass

                # --- Quit ---
                elif k in ("q", "Q", Keys.ControlC, Keys.ControlD):
                    player.stop()
                    state.save(state_path)
                    print("\n  State saved. Bye.")
                    return

                break

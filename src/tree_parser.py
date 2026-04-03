"""Parse available_reactions.md into a navigable tree."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class TreeNode:
    name: str
    path: str           # destination relative path, e.g. "characters_voice/buttoncomments/comment_bleed"
                        # empty string for virtual group nodes (not a valid destination)
    description: str
    children: list["TreeNode"] = field(default_factory=list)
    expanded: bool = False
    is_group: bool = False  # True = virtual container, not selectable


def _strip(s: str) -> str:
    return s.strip()


def parse_reactions(md_path: Path) -> list[TreeNode]:
    """Return list of root TreeNodes parsed from the markdown table."""
    lines = md_path.read_text(encoding="utf-8").splitlines()

    rows: list[tuple[str, str, str, str]] = []
    for line in lines:
        if not line.startswith("|"):
            continue
        parts = [_strip(p) for p in line.split("|")]
        # parts[0] is empty (before first |), parts[-1] is empty (after last |)
        cells = [p for p in parts if p != "---"]
        cells = parts[1:-1]  # strip leading/trailing empty strings from split
        if len(cells) < 4:
            continue
        grandparent, parent, folder, description = cells[0], cells[1], cells[2], cells[3]
        # Skip header row
        if folder.lower() in ("folder", "---"):
            continue
        if grandparent == "Grandparent folder":
            continue
        rows.append((grandparent, parent, folder, description))

    # Build index structures
    # groups: grandparent name → TreeNode (virtual, is_group=True)
    # mid_nodes: (grandparent, parent, folder) → TreeNode for mid-level
    # We'll build the tree bottom-up

    roots: list[TreeNode] = []
    groups: dict[str, TreeNode] = {}       # grandparent_name → group node
    mid_nodes: dict[str, TreeNode] = {}    # "parent/folder" → mid-level node

    for grandparent, parent, folder, description in rows:
        if not grandparent and not parent:
            # Root leaf: | | | bhs |
            node = TreeNode(name=folder, path=folder, description=description)
            roots.append(node)

        elif not grandparent and parent:
            # Mid-level node: | | characters_voice | buttoncomments |
            # Ensure virtual group for `parent` exists
            if parent not in groups:
                group = TreeNode(name=parent + "/", path="", description="", is_group=True)
                groups[parent] = group
                roots.append(group)
            mid_node = TreeNode(
                name=folder,
                path=f"{parent}/{folder}",
                description=description,
            )
            groups[parent].children.append(mid_node)
            mid_nodes[f"{parent}/{folder}"] = mid_node

        else:
            # Leaf: | characters_voice | buttoncomments | comment_bleed |
            leaf = TreeNode(
                name=folder,
                path=f"{grandparent}/{parent}/{folder}",
                description=description,
            )
            mid_key = f"{grandparent}/{parent}"
            if mid_key in mid_nodes:
                mid_nodes[mid_key].children.append(leaf)
            else:
                # Orphan — attach to group or roots directly
                if grandparent in groups:
                    groups[grandparent].children.append(leaf)
                else:
                    roots.append(leaf)

    return roots


def flat_visible(nodes: list[TreeNode]) -> list[TreeNode]:
    """Return in-order list of currently visible nodes (respects expanded flags)."""
    result: list[TreeNode] = []
    for node in nodes:
        result.append(node)
        if node.children and node.expanded:
            result.extend(flat_visible(node.children))
    return result


def find_node_by_path(roots: list[TreeNode], path: str) -> Optional[TreeNode]:
    """Return the TreeNode whose .path == path, or None."""
    for node in roots:
        if node.path == path:
            return node
        found = find_node_by_path(node.children, path)
        if found:
            return found
    return None


def apply_custom_folders(roots: list[TreeNode], custom_folders: list[dict]) -> None:
    """Inject persisted custom folders back into the tree (called on resume)."""
    for entry in custom_folders:
        parent_path = entry["parent_path"]
        name = entry["name"]
        parent = find_node_by_path(roots, parent_path)
        if parent is None:
            continue
        if any(c.name == name for c in parent.children):
            continue  # already present, skip duplicate
        parent.children.append(TreeNode(
            name=name,
            path=f"{parent_path}/{name}",
            description="Custom folder",
        ))

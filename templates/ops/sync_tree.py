"""
ops/sync_tree.py

Portable directory tree synchronizer for docs/structure.md.
Stdlib-only; regenerates the `## Directory Tree` section from repository root.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

EXCLUDE_DIRS = frozenset(
    {
        ".git",
        ".claude",
        ".agents",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        "graphify-out",
        ".serena",
        ".vs",
        ".vscode",
        ".idea",
        ".superpowers",
        ".kiro",
        ".ipynb_checkpoints",
        "OLD",
        "data",
        "scratch",
        "current_output",
        "dist",
        "build",
    }
)

EXCLUDE_DIR_PREFIXES = (".",)
EXCLUDE_DIR_SUFFIXES = ()
EXCLUDE_DIR_SUBSTRINGS = ("current_output", "_archive_")

EXCLUDE_EXTENSIONS = frozenset(
    {
        ".pyc",
        ".pyo",
        ".png",
        ".jpg",
        ".jpeg",
        ".csv",
        ".tsv",
        ".parquet",
        ".h5",
        ".npz",
        ".npy",
        ".pdf",
        ".mp4",
        ".pkl",
        ".pickle",
        ".log",
        ".err",
        ".mmap",
        ".tif",
        ".tiff",
        ".gif",
        ".webp",
        ".svg",
        ".html",
    }
)


def _is_excluded_dir(
    dirname: str,
    exclude_dirs=EXCLUDE_DIRS,
    exclude_dir_prefixes=EXCLUDE_DIR_PREFIXES,
    exclude_dir_suffixes=EXCLUDE_DIR_SUFFIXES,
    exclude_dir_substrings=EXCLUDE_DIR_SUBSTRINGS,
) -> bool:
    """Return True if a directory name matches any tree exclusion rule."""
    if dirname in exclude_dirs:
        return True
    if exclude_dir_prefixes and dirname.startswith(exclude_dir_prefixes):
        return True
    if exclude_dir_suffixes and dirname.endswith(exclude_dir_suffixes):
        return True
    return any(sub in dirname for sub in exclude_dir_substrings)


def _is_excluded_file(
    rel_dir_parts: tuple[str, ...],
    filename: str,
    exclude_extensions=EXCLUDE_EXTENSIONS,
) -> bool:
    """Return True if a file extension is in exclude_extensions."""
    del rel_dir_parts
    return Path(filename).suffix.lower() in exclude_extensions


def generate_tree(
    startpath,
    exclude_dirs=None,
    exclude_dir_prefixes=EXCLUDE_DIR_PREFIXES,
    exclude_dir_suffixes=EXCLUDE_DIR_SUFFIXES,
    exclude_dir_substrings=EXCLUDE_DIR_SUBSTRINGS,
    exclude_extensions=EXCLUDE_EXTENSIONS,
) -> str:
    """Build a markdown directory tree rooted at startpath."""
    if exclude_dirs is None:
        exclude_dirs = EXCLUDE_DIRS

    tree_str = ""
    startpath = Path(startpath).resolve()

    for root, dirs, files in os.walk(startpath):
        dirs[:] = [
            d
            for d in dirs
            if not _is_excluded_dir(
                d,
                exclude_dirs=exclude_dirs,
                exclude_dir_prefixes=exclude_dir_prefixes,
                exclude_dir_suffixes=exclude_dir_suffixes,
                exclude_dir_substrings=exclude_dir_substrings,
            )
        ]
        dirs.sort()
        files.sort()

        rel_path = Path(root).relative_to(startpath)
        rel_dir_parts = () if rel_path == Path(".") else rel_path.parts
        level = len(rel_dir_parts)
        indent = " " * 4 * level
        folder = startpath.name if level == 0 else rel_dir_parts[-1]

        tree_str += f"{indent}- **{folder}/**\n"

        subindent = " " * 4 * (level + 1)
        for f in files:
            if not _is_excluded_file(rel_dir_parts, f, exclude_extensions):
                tree_str += f"{subindent}- {f}\n"

    return tree_str


def sync_structure_md(root_dir: Path | None = None) -> Path:
    """Regenerate the ## Directory Tree section in docs/structure.md."""
    resolved_root = (
        Path(__file__).resolve().parent.parent
        if root_dir is None
        else Path(root_dir).resolve()
    )
    structure_md = resolved_root / "docs" / "structure.md"
    structure_md.parent.mkdir(parents=True, exist_ok=True)

    if structure_md.exists():
        content = structure_md.read_text(encoding="utf-8")
    else:
        content = (
            "# Project Architecture Structure\n\n"
            "This document outlines the directory structure of the repository.\n"
        )

    tree = generate_tree(resolved_root)
    tree_block = f"\n## Directory Tree\n\n{tree}\n"

    if "## Directory Tree" in content:
        # `rstrip` prevents blank-line growth between the preamble and `tree_block`.
        parts = content.split("## Directory Tree")
        content = parts[0].rstrip() + "\n" + tree_block
    else:
        content = content.rstrip() + "\n" + tree_block

    structure_md.write_text(content, encoding="utf-8")
    print("Successfully synchronized docs/structure.md with current directory tree.")
    return structure_md


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for directory tree synchronization."""
    parser = argparse.ArgumentParser(
        description="Synchronize docs/structure.md with the current repository tree."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root directory (default: parent of ops/).",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    sync_structure_md(args.root)

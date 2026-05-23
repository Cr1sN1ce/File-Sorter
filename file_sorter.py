#!/usr/bin/env python3
"""
file_sorter.py - CLI File Sorting Utility
==========================================
Sorts files in a specified directory into categorized subdirectories
(img/, video/, docs/, exe/, another/) based on file extensions.

Usage:
    python file_sorter.py
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

EXTENSION_MAP: dict[str, set[str]] = {
    "img": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp",
        ".tiff", ".tif", ".ico", ".raw", ".cr2", ".nef", ".heic",
        ".heif", ".avif", ".jfif",
    },
    "video": {
        ".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".webm",
        ".m4v", ".mpeg", ".mpg", ".3gp", ".ogv", ".ts", ".vob",
        ".rm", ".rmvb", ".divx",
    },
    "docs": {
        ".pdf", ".doc", ".docx", ".txt", ".xlsx", ".xls", ".pptx",
        ".ppt", ".odt", ".ods", ".odp", ".csv", ".rtf", ".md",
        ".epub", ".mobi", ".xml", ".json", ".yaml", ".yml",
        ".html", ".htm",
    },
    "exe": {
        ".exe", ".msi", ".bat", ".sh", ".cmd", ".ps1", ".dmg",
        ".pkg", ".deb", ".rpm", ".appimage",
    },
}

CATEGORY_LABELS: dict[str, str] = {
    "img":     "IMAGES",
    "video":   "VIDEOS",
    "docs":    "DOCS",
    "exe":     "EXE",
    "another": "ANOTHER (miscellaneous)",
}

def detect_category(file_path: Path) -> str:
    """Return the category key for *file_path* based on its extension."""
    ext = file_path.suffix.lower()
    for category, extensions in EXTENSION_MAP.items():
        if ext in extensions:
            return category
    return "another"


def ensure_dir(directory: Path) -> None:
    """Create *directory* (and any parents) if it does not already exist."""
    directory.mkdir(parents=True, exist_ok=True)


def resolve_destination(dest_dir: Path, filename: str) -> Path:
    """
    Return a safe destination path that never overwrites an existing file.
    If *filename* already exists in *dest_dir*, a numeric suffix is appended
    (e.g. report(1).txt, report(2).txt …).
    """
    dest = dest_dir / filename
    if not dest.exists():
        return dest

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem}({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def move_file(src: Path, dest_dir: Path) -> tuple[bool, str]:
    """
    Move *src* into *dest_dir*.

    Returns
    -------
    (success, message) — *success* is True when the move completed without
    error; *message* is a human-readable description of the outcome.
    """
    ensure_dir(dest_dir)
    dest = resolve_destination(dest_dir, src.name)
    try:
        shutil.move(str(src), str(dest))
        rel = dest.relative_to(dest_dir.parent)
        return True, f"Moved  '{src.name}'  →  '{rel}'"
    except PermissionError as exc:
        return False, f"ERROR  '{src.name}'  — permission denied: {exc}"
    except Exception as exc:  # noqa: BLE001
        return False, f"ERROR  '{src.name}'  — {exc}"


def sort_files(
    target: Path,
    categories: set[str] | None = None,
) -> list[tuple[bool, str]]:
    """
    Scan *target* for files and move each one whose category is in
    *categories* into the appropriate subdirectory.

    Parameters
    ----------
    target      : directory to scan (non-recursively).
    categories  : set of category keys to process; ``None`` means all.

    Returns
    -------
    List of (success, message) tuples — one per file that was considered.
    """
    results: list[tuple[bool, str]] = []

    if not target.is_dir():
        results.append((False, f"ERROR — '{target}' is not a valid directory."))
        return results

    candidates = [
        p for p in target.iterdir()
        if p.is_file() and p.name != "sorting_report.txt"
    ]

    if not candidates:
        results.append((False, "No files found in the target directory."))
        return results

    all_categories = set(EXTENSION_MAP.keys()) | {"another"}
    active = categories if categories is not None else all_categories

    for file_path in sorted(candidates):
        category = detect_category(file_path)
        if category not in active:
            continue
        dest_dir = target / category
        ok, msg = move_file(file_path, dest_dir)
        results.append((ok, msg))

    return results

def write_report(
    target: Path,
    results: list[tuple[bool, str]],
    operation: str,
) -> Path:
    """
    Write a plain-text sorting report to *target/sorting_report.txt*.

    Returns the path to the written report.
    """
    report_path = target / "sorting_report.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    successes = [msg for ok, msg in results if ok]
    errors    = [msg for ok, msg in results if not ok]

    lines: list[str] = [
        "=" * 60,
        "  FILE SORTER — Sorting Report",
        "=" * 60,
        f"  Timestamp : {timestamp}",
        f"  Directory : {target}",
        f"  Operation : {operation}",
        f"  Processed : {len(results)} file(s)",
        f"  Succeeded : {len(successes)}",
        f"  Errors    : {len(errors)}",
        "=" * 60,
        "",
    ]

    if successes:
        lines.append("[ Moved successfully ]")
        lines.extend(f"  {msg}" for msg in successes)
        lines.append("")

    if errors:
        lines.append("[ Errors ]")
        lines.extend(f"  {msg}" for msg in errors)
        lines.append("")

    lines.append("=" * 60)
    lines.append("  End of report")
    lines.append("=" * 60)

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


BANNER = r"""
  _____ _ _        _____            _
 |  ___(_) | ___  / ____|___  _ __| |_ ___ _ __
 | |_  | | |/ _ \| |  / _ \| '__| __/ _ \ '__|
 |  _| | | |  __/| | | (_) | |  | ||  __/ |
 |_|   |_|_|\___| \___|___/|_|   \__\___|_|

        CLI File Sorting Utility  v1.0
"""

MENU = """
  ┌─────────────────────────────────────────┐
  │           Choose a sort mode            │
  ├─────────────────────────────────────────┤
  │  [1]  Auto-sort everything              │
  │  [2]  Sort IMAGES only                  │
  │  [3]  Sort VIDEOS only                  │
  │  [4]  Sort DOCS only                    │
  │  [5]  Sort EXE only                     │
  │  [6]  Sort ANOTHER (misc) only          │
  │  [0]  Exit                              │
  └─────────────────────────────────────────┘
"""

MENU_OPTIONS: dict[str, tuple[str, set[str] | None]] = {
    "1": ("Auto-sort everything",            None),
    "2": ("Sort IMAGES only",                {"img"}),
    "3": ("Sort VIDEOS only",                {"video"}),
    "4": ("Sort DOCS only",                  {"docs"}),
    "5": ("Sort EXE only",                   {"exe"}),
    "6": ("Sort ANOTHER (miscellaneous) only", {"another"}),
}


def print_separator(char: str = "─", width: int = 50) -> None:
    print(f"\n  {char * width}\n")


def prompt_directory() -> Path:
    """Repeatedly ask the user for a valid directory path."""
    while True:
        raw = input("  Enter the target folder path: ").strip()
        if not raw:
            print("  ⚠  Path cannot be empty. Please try again.\n")
            continue
        path = Path(raw).expanduser().resolve()
        if path.is_dir():
            return path
        print(f"  ⚠  '{raw}' is not a valid directory. Please try again.\n")


def prompt_menu_choice() -> str:
    """Display the menu and return the user's validated choice."""
    print(MENU)
    while True:
        choice = input("  Your choice: ").strip()
        if choice in {*MENU_OPTIONS.keys(), "0"}:
            return choice
        print("  ⚠  Invalid choice — please enter a number from 0 to 6.\n")


def main() -> None:
    print(BANNER)

    while True:
        print_separator()
        print("  Step 1 of 2 — Target directory\n")
        target = prompt_directory()
        print(f"\n  ✔  Directory set to: {target}")

        print_separator()
        print("  Step 2 of 2 — Choose sort mode")
        choice = prompt_menu_choice()

        if choice == "0":
            print("\n  Goodbye!\n")
            break

        operation, categories = MENU_OPTIONS[choice]

        print_separator()
        print(f"  Running: {operation} …\n")

        results = sort_files(target, categories)

        # Print a brief live summary to stdout
        for ok, msg in results:
            icon = "  ✔" if ok else "  ✘"
            print(f"{icon}  {msg}")

        report_path = write_report(target, results, operation)

        successes = sum(1 for ok, _ in results if ok)
        errors    = sum(1 for ok, _ in results if not ok)

        print_separator()
        print(f"  Done!  {successes} file(s) moved, {errors} error(s).")
        print(f"  Report saved to: {report_path}\n")

        again = input("  Sort another directory? [y/N]: ").strip().lower()
        if again != "y":
            print("\n  Goodbye!\n")
            break
        print()


if __name__ == "__main__":
    main()

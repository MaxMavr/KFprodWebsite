from collections.abc import Callable
from pathlib import Path


def find_duplicate_texts(
    page_folders: list[Path], read_values: Callable[[Path], list[str]]
) -> dict[str, list[Path]]:
    """Group metadata across pages, ignoring whitespace and case."""
    groups: dict[str, list[Path]] = {}
    labels: dict[str, str] = {}
    for folder in page_folders:
        try:
            values = read_values(folder)
        except (OSError, UnicodeError):
            # Read errors are reported by the corresponding page check.
            continue
        for value in values:
            text = " ".join(value.split())
            if not text:
                continue
            key = text.casefold()
            labels.setdefault(key, text)
            folders = groups.setdefault(key, [])
            if folder not in folders:
                folders.append(folder)
    return {labels[key]: folders for key, folders in groups.items() if len(folders) > 1}

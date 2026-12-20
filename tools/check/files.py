from pathlib import Path
from unicodedata import name as unicode_name

from utils.site import SITE_ROOT, walk_site


def check_files() -> list[Path]:
    """Return file and folder names containing Cyrillic."""
    cyrillic_paths = []

    for folder, directories, filenames in walk_site(SITE_ROOT):
        for name in (*directories, *filenames):
            if any("CYRILLIC" in unicode_name(character, "") for character in name):
                cyrillic_paths.append(folder / name)

    return sorted(cyrillic_paths)

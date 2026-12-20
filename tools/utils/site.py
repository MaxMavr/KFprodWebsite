from collections.abc import Iterator
from os import walk
from pathlib import Path


SITE_ROOT = Path(__file__).resolve().parents[2]
EXCLUDED_DIRS = {"junk", "tools", "__pycache__"}
IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp",
    ".tif", ".tiff", ".ico", ".avif", ".svg",
}


def walk_site(root: Path = SITE_ROOT) -> Iterator[tuple[Path, list[str], list[str]]]:
    """Walk site directories, skipping excluded and hidden directories."""
    def report_error(error: OSError) -> None:
        raise error

    for current_dir, directories, filenames in walk(root, onerror=report_error):
        directories[:] = [
            name for name in directories
            if not name.startswith(".") and name.casefold() not in EXCLUDED_DIRS
        ]
        yield Path(current_dir), directories, filenames

from pathlib import Path

from utils.site import SITE_ROOT, walk_site


def get_page_folders() -> list[Path]:
    return sorted(
        folder for folder, _, filenames in walk_site(SITE_ROOT)
        if "index.html" in filenames
    )

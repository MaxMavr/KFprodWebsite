from collections import Counter

from utils.list_projects import get_page_folders
from utils.site import SITE_ROOT


def get_page_counts() -> dict[str, int]:
    counts: Counter[str] = Counter()
    for folder in get_page_folders():
        relative = folder.relative_to(SITE_ROOT)
        section = relative.parts[0] if relative.parts else "/"
        counts[section] += 1
    return dict(sorted(counts.items()))

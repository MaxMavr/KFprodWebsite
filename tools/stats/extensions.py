from collections import Counter
from pathlib import Path

from utils.site import SITE_ROOT, walk_site


def get_extension_counts() -> dict[str, int]:
    extensions: Counter[str] = Counter()
    for _, _, filenames in walk_site(SITE_ROOT):
        extensions.update(Path(name).suffix.casefold() for name in filenames)

    return dict(sorted(extensions.items(), key=lambda item: (-item[1], item[0])))

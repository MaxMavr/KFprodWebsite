from pathlib import Path

from utils.page import read_page


def check_ids(page_folder: Path) -> list[str]:
    parser, _ = read_page(page_folder)
    return [
        f"id={value!r} повторяется {count} раз"
        for value, count in sorted(parser.ids.items())
        if count > 1
    ]

from pathlib import Path

from check.metadata import find_duplicate_texts
from utils.page import read_page


def check_title(page_folder: Path) -> list[str]:
    parser, _ = read_page(page_folder)
    if not parser.titles:
        return ["нет <title>"]
    if any(not title.strip() for title in parser.titles):
        return ["пустой <title>"]
    return []


def find_duplicate_titles(page_folders: list[Path]) -> dict[str, list[Path]]:
    return find_duplicate_texts(page_folders, lambda folder: read_page(folder)[0].titles)


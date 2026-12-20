from pathlib import Path

from check.metadata import find_duplicate_texts
from utils.page import PageParser


def read_descriptions(page_folder: Path) -> list[str]:
    content = (page_folder / "index.html").read_text(encoding="utf-8-sig")
    parser = PageParser()
    parser.feed(content)
    parser.close()
    return parser.descriptions


def check_description(page_folder: Path) -> str | None:
    try:
        descriptions = read_descriptions(page_folder)
    except (OSError, UnicodeError) as error:
        return f"не удалось прочитать index.html: {error}"

    if not descriptions:
        return "нет meta description"
    if not any(description.strip() for description in descriptions):
        return "пустое meta description"
    return None


def find_duplicate_descriptions(page_folders: list[Path]) -> dict[str, list[Path]]:
    return find_duplicate_texts(page_folders, read_descriptions)

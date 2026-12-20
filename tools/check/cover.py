from pathlib import Path


def check_cover(page_folder: Path) -> str | None:
    if any((page_folder / "img" / name).is_file() for name in ("cover.webp", "cover.svg")):
        return None
    return "нет img/cover.webp или img/cover.svg"

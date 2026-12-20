from pathlib import Path

from utils.page import expand_ssi


def check_ssi(page_folder: Path) -> list[str]:
    _, issues = expand_ssi(page_folder / "index.html")
    return issues

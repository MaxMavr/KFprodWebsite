import re

from utils.site import SITE_ROOT


VERSION_BADGE = re.compile(
    r"""(https://img\.shields\.io/badge/version-)[^"'\s<>]+(-[0-9a-fA-F]{6})(?=["'\s<>])"""
)


def generate_readme(version: str) -> str:
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Версия должна быть в формате 1.3.3")
    content = (SITE_ROOT / "README.md").read_bytes().decode("utf-8")
    updated, count = VERSION_BADGE.subn(lambda match: match[1] + version + match[2], content)
    if count != 1:
        raise ValueError(f"В README.md должен быть один бейдж версии, найдено: {count}")
    return updated

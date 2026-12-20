import re
from datetime import datetime
from pathlib import Path

from utils.site import SITE_ROOT


TEMPLATE = Path(__file__).parent / "templates" / "htaccess.conf"


def generate_htaccess(page_folders: list[Path], built_at: datetime) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count("<!-- build-time -->") != 1:
        raise ValueError("В шаблоне htaccess.conf должен быть один маркер <!-- build-time -->")

    chapters: dict[str, set[str]] = {}
    aliases: dict[str, str] = {}
    for folder in page_folders:
        relative = folder.relative_to(SITE_ROOT)
        # Short addresses are generated for pages directly inside a section.
        if len(relative.parts) != 2:
            continue
        chapter, name = relative.parts
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", chapter) or not re.fullmatch(r"[a-zA-Z0-9._-]+", name):
            raise ValueError(f"Неподдерживаемые символы в адресе: {relative.as_posix()}")
        key = name.casefold()
        page_path = relative.as_posix()
        if key in aliases and aliases[key] != page_path:
            raise ValueError(f"Короткий адрес /{name}/ неоднозначен: {aliases[key]} и {page_path}")
        aliases[key] = page_path
        chapters.setdefault(chapter, set()).add(name)

    sections = [template.replace("<!-- build-time -->", built_at.strftime("%d.%m.%Y %H:%M")).rstrip()]
    for chapter, names in sorted(chapters.items()):
        pattern = "|".join(re.escape(name) for name in sorted(names, key=str.casefold))
        sections.append(
            f'# {chapter.replace("-", " ").capitalize()}\n'
            f'RewriteRule ^({pattern})/?$ /{chapter}/$1/ [R=301,L,NC]'
        )
    return "\n\n\n".join(sections) + "\n"

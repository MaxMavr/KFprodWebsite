from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote

from utils.site import SITE_ROOT


TEMPLATE = Path(__file__).parent / "templates" / "all_pages.html"

READY_PAGES = {
    "articles/artemy",
    "articles/community-circle",
    "articles/crystallization",
    "articles/quiet-dan",
    "fonts/melectron",
    "fonts/morfin",
    "fonts/nuqun",
    "other-pages/cv",
    "other-pages/fonts",
    "other-pages/personal",
    "other-pages/showreel",
    "other-pages/social",
    "other-pages/useful",
    "other-pages/vibes",
    "personal-projects/1523tv",
    "personal-projects/birthday",
    "personal-projects/desktops",
    "personal-projects/kfbrand",
    "personal-projects/minecraft-posters",
    "personal-projects/posters",
    "projects/aesthete",
    "projects/almaz",
    "projects/amusevill",
    "projects/amusics",
    "projects/default",
    "projects/lumet",
    "projects/mix",
    "projects/morfinizm",
    "projects/morfinizm-lyrics",
    "projects/moti",
    "projects/oqun",
    "projects/wild-mathing",
    "service-pages/404",
    "service-pages/all-pages",
}
DRAFT_PAGES = {
    "articles/nicotine",
    "projects/1ppc",
    "projects/bio-point",
    "projects/ohmt",
    "projects/stickers",
}


def generate_all_pages(page_folders: list[Path], version: str, version_name: str, built_at: datetime) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    for marker in ("<!-- page-buttons -->", "<!-- build-info -->"):
        if template.count(marker) != 1:
            raise ValueError(f"В шаблоне all_pages.html должен быть один маркер {marker}")

    folders = sorted(
        set(page_folders) - {SITE_ROOT},
        key=lambda folder: (folder.name.casefold(), folder.relative_to(SITE_ROOT).as_posix()),
    )
    buttons = []
    for folder in folders:
        page_path = folder.relative_to(SITE_ROOT).as_posix()
        if page_path in READY_PAGES:
            color = "colored"
        elif page_path in DRAFT_PAGES:
            color = "white"
        else:
            color = "black"
        href = "/" + quote(page_path, safe="/") + "/"
        buttons.append(
            f'        <a class="button {color}" target="_blank" href="{escape(href, quote=True)}">\n'
            f'          {escape(folder.name)}\n'
            '        </a>'
        )

    build_info = f"{version_name} v{version}".strip() + built_at.strftime(" %d.%m.%Y %H:%M")
    return template.replace("<!-- page-buttons -->", "\n".join(buttons)).replace(
        "<!-- build-info -->", escape(build_info)
    )

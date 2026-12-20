from pathlib import Path

from utils.page import css_references, display_path, read_page, resolve_reference


def check_links(page_folder: Path) -> list[str]:
    parser, _ = read_page(page_folder)
    source = page_folder / "index.html"
    issues = []
    visited_css = set()
    seen_references = set()

    def check_reference(reference: str, owner: Path, navigation: bool = False, base_href: str = "") -> None:
        key = (reference, owner, navigation, base_href)
        if key in seen_references:
            return
        seen_references.add(key)
        try:
            target = resolve_reference(reference, owner, base_href)
        except ValueError as error:
            issues.append(f"{display_path(owner)}: {reference}: {error}")
            return
        if target is None:
            return
        if navigation and target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            issues.append(f"{display_path(owner)}: не найден {reference}")
            return
        if target.suffix.casefold() == ".css" and target not in visited_css:
            visited_css.add(target)
            try:
                content = target.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError) as error:
                issues.append(f"{display_path(target)}: не удалось прочитать CSS: {error}")
                return
            for css_reference in css_references(content):
                check_reference(css_reference, target)

    for reference, navigation in parser.references:
        check_reference(reference, source, navigation, parser.base_href)
    for style in parser.styles:
        for reference in css_references(style):
            check_reference(reference, source, base_href=parser.base_href)
    return issues

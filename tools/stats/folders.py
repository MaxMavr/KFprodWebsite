from pathlib import Path

from utils.list_projects import get_page_folders
from utils.page import css_references, read_page, resolve_reference
from utils.site import IMAGE_EXTENSIONS, SITE_ROOT, walk_site


def get_folder_stats() -> dict[str, dict[str, int]]:
    sections: dict[str, dict[str, int]] = {}
    for folder, _, filenames in walk_site(SITE_ROOT):
        relative = folder.relative_to(SITE_ROOT)
        section = relative.parts[0] if relative.parts else "/"
        stats = sections.setdefault(section, {"files": 0, "size": 0, "unavailable": 0})
        for name in filenames:
            stats["files"] += 1
            try:
                stats["size"] += (folder / name).stat().st_size
            except OSError:
                stats["unavailable"] += 1
    return dict(sorted(sections.items(), key=lambda item: (-item[1]["size"], item[0])))


def get_page_resource_stats() -> list[dict]:
    results = []
    for folder in get_page_folders():
        source = folder / "index.html"
        parser, read_issues = read_page(folder)
        resources: dict[Path, int] = {}
        images: set[Path] = set()
        stylesheets: set[Path] = set()
        scripts: set[Path] = set()
        unavailable = set(read_issues)

        def add_resource(reference: str, owner: Path, kind: str = "other", base_href: str = "") -> None:
            try:
                target = resolve_reference(reference, owner, base_href)
            except ValueError:
                unavailable.add(f"{owner}: {reference}")
                return
            if target is None:
                return
            # HTML documents and SSI fragments are not separate page resources.
            if target.suffix.casefold() in {".html", ".htm"}:
                return
            if not target.is_file():
                unavailable.add(str(target))
                return
            extension = target.suffix.casefold()
            if kind == "image" or extension in IMAGE_EXTENSIONS:
                images.add(target)
            if kind == "css" or extension == ".css":
                stylesheets.add(target)
            if kind == "js" or extension in {".js", ".mjs"}:
                scripts.add(target)
            if target in resources:
                return
            try:
                resources[target] = target.stat().st_size
            except OSError:
                unavailable.add(str(target))
                return
            if target in stylesheets:
                try:
                    css = target.read_text(encoding="utf-8-sig")
                except (OSError, UnicodeError):
                    unavailable.add(str(target))
                    return
                for css_reference in css_references(css):
                    add_resource(css_reference, target)

        for reference, kind in parser.resources:
            add_resource(reference, source, kind, parser.base_href)
        for style in parser.styles:
            for reference in css_references(style):
                add_resource(reference, source, base_href=parser.base_href)

        results.append({
            "path": source,
            "images": len(images),
            "css": len(stylesheets),
            "js": len(scripts),
            "size": sum(resources.values()),
            "unavailable": len(unavailable),
        })
    return results

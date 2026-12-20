import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from utils.site import SITE_ROOT


SSI_PATTERN = re.compile(r"<!--\s*#include\b(.*?)-->", re.IGNORECASE | re.DOTALL)
SSI_PATH = re.compile(r"""\b(virtual|file)\s*=\s*(["'])(.*?)\2""", re.IGNORECASE | re.DOTALL)
CSS_PATTERN = re.compile(
    r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)|@import\s+(?:"([^"]*)"|'([^']*)')""",
    re.IGNORECASE,
)


def display_path(path: Path) -> str:
    return path.relative_to(SITE_ROOT).as_posix()


def resolve_reference(reference: str, source: Path, base_href: str = "") -> Path | None:
    reference = reference.strip()
    if not reference or reference.startswith("#") or reference.casefold().startswith("var("):
        return None
    source_url = "/" + display_path(source)
    base_url = urljoin(source_url, base_href)
    parsed = urlsplit(urljoin(base_url, reference))
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if "\0" in path:
        raise ValueError("нулевой символ в адресе")
    try:
        target = (SITE_ROOT / path.lstrip("/")).resolve()
    except (OSError, RuntimeError) as error:
        raise ValueError(f"не удалось разрешить путь: {error}") from error
    if not target.is_relative_to(SITE_ROOT):
        raise ValueError("путь выходит за корень сайта")
    return target


def css_references(content: str) -> list[str]:
    content = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)
    return [
        next(value for value in match.groups() if value is not None).strip()
        for match in CSS_PATTERN.finditer(content)
    ]


def expand_ssi(source: Path, stack: tuple[Path, ...] = ()) -> tuple[str, list[str]]:
    try:
        source = source.resolve()
        if source in stack:
            return "", [f"{display_path(source)}: циклическая SSI-вставка"]
        content = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError, RuntimeError) as error:
        return "", [f"{display_path(source)}: не удалось прочитать файл: {error}"]

    issues = []

    def replace_include(match: re.Match) -> str:
        attribute = SSI_PATH.search(match.group(1))
        if attribute is None:
            issues.append(f"{display_path(source)}: SSI-вставка без file или virtual")
            return ""
        kind, _, reference = attribute.groups()
        reference = reference.strip()
        try:
            if kind.casefold() == "virtual":
                reference = "/" + reference.lstrip("/")
            target = resolve_reference(reference, source)
            if target is None or not target.is_file():
                issues.append(f"{display_path(source)}: нет SSI-файла {reference}")
                return ""
            fragment, nested_issues = expand_ssi(target, (*stack, source))
            issues.extend(nested_issues)
            return fragment
        except (OSError, ValueError, RecursionError) as error:
            issues.append(f"{display_path(source)}: SSI {reference}: {error}")
            return ""

    return SSI_PATTERN.sub(replace_include, content), issues


def srcset_references(srcset: str) -> list[str]:
    """Read candidates without splitting commas inside data URLs."""
    references = []
    position = 0
    while match := re.match(r"[\s,]*([^\s]+)", srcset[position:]):
        reference = match[1]
        position += match.end()
        if reference.endswith(","):
            reference = reference.rstrip(",")
        else:
            # Skip descriptors (1x, 640w) up to the next candidate.
            comma = srcset.find(",", position)
            position = len(srcset) if comma == -1 else comma + 1
        if reference:
            references.append(reference)
    return references


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titles: list[str] = []
        self.descriptions: list[str] = []
        self.ids: Counter[str] = Counter()
        self.references: list[tuple[str, bool]] = []
        self.styles: list[str] = []
        self.resources: list[tuple[str, str]] = []
        self.base_href = ""
        self._has_base_href = False
        self.in_title = False
        self.in_style = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if attributes.get("id") is not None:
            self.ids[attributes["id"]] += 1
        if tag == "title":
            self.in_title = True
            self.titles.append("")
        if tag == "style":
            self.in_style = True
        if tag == "meta" and (attributes.get("name") or "").strip().casefold() == "description":
            self.descriptions.append(attributes.get("content") or "")
        if tag == "base":
            if not self._has_base_href and attributes.get("href") is not None:
                self.base_href = attributes["href"]
                self._has_base_href = True
        elif attributes.get("href"):
            self.references.append((attributes["href"], tag in {"a", "area"}))
        for name in ("src", "poster"):
            if attributes.get(name):
                self.references.append((attributes[name], False))
                kind = {"img": "image", "script": "js"}.get(tag, "other")
                if name == "poster":
                    kind = "image"
                self.resources.append((attributes[name], kind))
        if tag == "object" and attributes.get("data"):
            self.references.append((attributes["data"], False))
            self.resources.append((attributes["data"], "other"))
        if attributes.get("srcset"):
            for reference in srcset_references(attributes["srcset"]):
                self.references.append((reference, False))
                self.resources.append((reference, "image"))
        if tag == "link" and attributes.get("href"):
            relations = set((attributes.get("rel") or "").casefold().split())
            if "stylesheet" in relations:
                self.resources.append((attributes["href"], "css"))
            elif "modulepreload" in relations:
                self.resources.append((attributes["href"], "js"))
            elif "preload" in relations:
                kind = {"image": "image", "style": "css", "script": "js"}.get(
                    (attributes.get("as") or "").casefold(), "other"
                )
                self.resources.append((attributes["href"], kind))
            elif relations & {"icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon", "manifest"}:
                self.resources.append((attributes["href"], "other"))
        if attributes.get("style"):
            self.styles.append(attributes["style"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "style":
            self.in_style = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.titles[-1] += data
        if self.in_style:
            self.styles.append(data)


def read_page(page_folder: Path) -> tuple[PageParser, list[str]]:
    content, issues = expand_ssi(page_folder / "index.html")
    parser = PageParser()
    parser.feed(content)
    parser.close()
    return parser, issues

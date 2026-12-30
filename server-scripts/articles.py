#!/opt/python/python-3.8.8/bin/python

import json
import os
from datetime import date
from pathlib import Path
import sys
from html.parser import HTMLParser
from urllib.parse import quote


ARTICLES_ROOT = Path(__file__).resolve().parents[1] / "articles"


class ArticleMetadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.in_title = False
        self.title_parts = []
        self.metadata = {}

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            attributes = dict(attrs)
            name = (attributes.get("name") or "").lower()
            content = attributes.get("content") or ""
            if name == "article-topics":
                content = self.metadata.get(name, "") + " " + content
            self.metadata[name] = content.strip()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "head":
            self.in_head = False
            self.in_title = False

    def handle_data(self, data):
        if self.in_head and self.in_title:
            self.title_parts.append(data)


def collect_articles(root):
    root = root.resolve()
    if not root.is_dir():
        raise OSError("Папка статей не найдена.")
    items = []
    warnings = []

    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.is_symlink() or folder.name.startswith("."):
            continue
        page = folder / "index.html"
        if not page.is_file():
            continue
        url = "/articles/" + quote(folder.name, safe="") + "/"
        try:
            page.resolve().relative_to(root)
            parser = ArticleMetadata()
            parser.feed(page.read_text(encoding="utf-8-sig"))
            parser.close()
        except (OSError, UnicodeError, ValueError):
            warnings.append({"url": url, "message": "Не удалось прочитать статью. Она пропущена."})
            continue
        title = " ".join("".join(parser.title_parts).split())
        if not title:
            warnings.append({"url": url, "message": "Не указан title. Статья пропущена."})
            continue
        metadata = parser.metadata
        article_date = metadata.get("article-date", "")
        try:
            if date.fromisoformat(article_date).isoformat() != article_date:
                raise ValueError("Неверный формат даты")
        except ValueError:
            article_date = None
            warnings.append({"url": url, "message": "Не указана корректная article-date. Статья помещена в конец списка."})
        cover = next((
            url + "img/" + name
            for name in ("cover.webp", "cover.svg")
            if (page.parent / "img" / name).is_file()
        ), None)
        if cover is None:
            warnings.append({"url": url, "message": "Не найдена обложка img/cover.webp или img/cover.svg."})
        items.append({
            "id": folder.name,
            "url": url,
            "title": title,
            "description": " ".join(metadata.get("description", "").split()),
            "cover": cover,
            "topics": list(dict.fromkeys(metadata.get("article-topics", "").lower().split())),
            "date": article_date,
        })
    items.sort(key=lambda item: item["date"] or "", reverse=True)
    return items, warnings


def response(payload, status="200 OK"):
    if status != "200 OK":
        print("Status: " + status)
    print("Content-Type: application/json; charset=utf-8")
    print("Cache-Control: no-store")
    print("X-Content-Type-Options: nosniff")
    print()
    if os.environ.get("REQUEST_METHOD") != "HEAD":
        print(json.dumps(payload, ensure_ascii=False))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        items, warnings = collect_articles(ARTICLES_ROOT)
    except OSError:
        print("Не удалось просканировать папку статей.", file=sys.stderr)
        response({"status": "error", "message": "Не удалось получить список статей."}, "500 Internal Server Error")
        return
    response({"status": "ok", "count": len(items), "items": items, "warnings": warnings})


if __name__ == "__main__":
    main()

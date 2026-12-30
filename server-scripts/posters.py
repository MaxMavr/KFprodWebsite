#!/opt/python/python-3.8.8/bin/python

import json
import os
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin


POSTERS_URL = "/personal-projects/posters/"
POSTERS_PAGE = Path(__file__).resolve().parents[1] / "personal-projects/posters/index.html"


class PostersParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.posters = []
        self.depth = 0
        self.item = None
        self.in_description = False
        self.title_tag = None
        self.title_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag == "div":
            if self.depth:
                self.depth += 1
            elif "poster" in classes:
                self.depth = 1
                self.item = None
                self.title_parts = []
        if not self.depth:
            return
        if tag in ("img", "video") and attrs.get("src") and attrs.get("id"):
            self.item = {
                "id": attrs["id"],
                "title": "",
                "type": "image" if tag == "img" else "video",
                "src": urljoin(POSTERS_URL, attrs["src"]),
                "link": None,
            }
        if tag == "section" and "description" in classes:
            self.in_description = True
        if self.in_description:
            if tag in ("p", "a") and not self.title_tag and not self.title_parts:
                self.title_tag = tag
            if tag == "a" and attrs.get("href") and self.item and self.item["link"] is None:
                self.item["link"] = urljoin(POSTERS_URL, attrs["href"])

    def handle_endtag(self, tag):
        if tag == self.title_tag:
            self.title_tag = None
        if tag == "section":
            self.in_description = False
        if tag == "div" and self.depth:
            self.depth -= 1
            if not self.depth:
                if self.item:
                    self.item["title"] = " ".join("".join(self.title_parts).split())
                    self.posters.append(self.item)
                self.item = None
                self.in_description = False
                self.title_tag = None

    def handle_data(self, data):
        if self.title_tag:
            self.title_parts.append(data)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        parser = PostersParser()
        parser.feed(POSTERS_PAGE.read_text(encoding="utf-8-sig"))
        parser.close()
        payload = {"posters": parser.posters}
    except (OSError, UnicodeError):
        print("Status: 500 Internal Server Error")
        payload = {"error": "Не удалось прочитать страницу постеров."}
    print("Content-Type: application/json; charset=utf-8")
    print("Cache-Control: no-store")
    print()
    if os.environ.get("REQUEST_METHOD") != "HEAD":
        print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()

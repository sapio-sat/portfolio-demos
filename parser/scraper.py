#!/usr/bin/env python3
"""Парсер каталогу інтернет-магазину (демо на навчальному сайті books.toscrape.com).

Збирає назву, ціну, рейтинг, наявність, категорію та посилання для кожного товару,
зберігає результат у data.json і data.csv для дашборду.

Запуск:  python3 scraper.py [--pages N]
Тільки стандартна бібліотека Python, без залежностей.
"""
import csv
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

BASE = "https://books.toscrape.com/"
UA = "Mozilla/5.0 (portfolio demo scraper)"
RATING = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
OUT = Path(__file__).parent


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


class ListPage(HTMLParser):
    """Розбирає сторінку каталогу: картки товарів і посилання на наступну сторінку."""

    def __init__(self):
        super().__init__()
        self.items, self.next = [], None
        self._item = None
        self._in_price = self._in_avail = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "article" and "product_pod" in cls:
            self._item = {}
        elif self._item is not None:
            if tag == "p" and "star-rating" in cls:
                self._item["rating"] = RATING.get(cls.split()[-1], 0)
            elif tag == "a" and a.get("title"):
                self._item["title"] = a["title"]
                self._item["href"] = a["href"]
            elif tag == "p" and "price_color" in cls:
                self._in_price = True
            elif tag == "p" and "availability" in cls:
                self._in_avail = True
        if tag == "li" and cls == "next":
            self._want_next = True
        elif tag == "a" and getattr(self, "_want_next", False):
            self.next, self._want_next = a["href"], False

    def handle_data(self, data):
        if self._in_price:
            self._item["price"] = float(re.sub(r"[^\d.]", "", data))
            self._in_price = False
        elif self._in_avail and data.strip():
            self._item["in_stock"] = "In stock" in data
            self._in_avail = False

    def handle_endtag(self, tag):
        if tag == "article" and self._item is not None:
            self.items.append(self._item)
            self._item = None


def category_of(html: str) -> str:
    crumbs = re.findall(r'<li>\s*<a href="[^"]*">([^<]+)</a>\s*</li>', html)
    return crumbs[-1].strip() if crumbs else "Other"


def main() -> None:
    pages = int(sys.argv[sys.argv.index("--pages") + 1]) if "--pages" in sys.argv else 10
    url, rows = urljoin(BASE, "catalogue/page-1.html"), []
    for n in range(pages):
        page = ListPage()
        page.feed(fetch(url))
        for it in page.items:
            link = urljoin(url, it["href"])
            detail = fetch(link)
            rows.append({
                "title": it["title"],
                "price_gbp": it["price"],
                "rating": it["rating"],
                "in_stock": it["in_stock"],
                "category": category_of(detail),
                "url": link,
            })
            time.sleep(0.15)  # бережемо сайт: не більше ~6 запитів на секунду
        print(f"сторінка {n + 1}: {len(page.items)} товарів, усього {len(rows)}")
        if not page.next:
            break
        url = urljoin(url, page.next)

    meta = {"source": BASE, "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "count": len(rows)}
    payload = json.dumps({"meta": meta, "items": rows}, ensure_ascii=False, indent=1)
    (OUT / "data.json").write_text(payload)
    (OUT / "data.js").write_text("window.DATA = " + payload + ";\n")  # для дашборду (працює і з file://)
    with open(OUT / "data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"готово: {len(rows)} товарів → data.json, data.csv")


if __name__ == "__main__":
    main()

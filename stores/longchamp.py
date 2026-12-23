"""Longchamp (longchamp.com, US): the women's and Le Pliage sale sections.

Salesforce Commerce Cloud pages. Each sale category page lists 48 product
tiles, one per color, and ``?start=N&sz=48`` pages through the rest
(``"searchNbResult": N`` gives the count). robots.txt (2026-11-30) allows
these category URLs but disallows filters (``prefn``/``prefv``,
``cgid``, ``srule``), ``?page=``, ``/on/demandware.store/`` and search,
which the scraper never uses.

A tile gives the name (``product-item__line``), "Color - Material"
(``product-item__style``), the sale price (``itemprop="price"
content``) and the struck-through regular price (``strike-through list
contentprice``). ``python -m stores.longchamp`` previews a live run.
"""

import html
import logging
import re
import time
import urllib.request
from dataclasses import dataclass

import robots
from categories import classify, material_of
from stores.base import Offer
from stores.shopify import StoreBlocked

logger = logging.getLogger("stores.longchamp")

DOMAIN = "www.longchamp.com"
BASE = f"https://{DOMAIN}"
PAGE_SIZE = 48
DELAY = 3.0
TIMEOUT = 30
MAX_PAGES_PER_SECTION = 10

SECTIONS = (
    "/us/en/sale/sales-us/women/sales_002_us/bags/sales_002xsa_us/",
    "/us/en/sale/sales-us/women/sales_002_us/small-leather-goods/sales_002500_us/",
    "/us/en/sale/sales-us/women/sales_002_us/travel/sales_002300_us/",
    "/us/en/sale/sales-us/women/sales_002_us/accessories/sales_002600_us/",
    "/us/en/sale/sales-us/le-pliage/lepliage-sales_us/bags/lepliage-bags-us/",
    "/us/en/sale/sales-us/le-pliage/lepliage-sales_us/small-leather-goods-accessories/lepliage-slg-us/",
)

# Longchamp names: "Le Pliage Xtra XS Pouch", "Le Foulonné Card holder".
_NOT_BAGS = re.compile(r"\bstole\b|scarf|\bbelt\b|luggage tag|passport cover|suitcase|trolley|umbrella|\bhat\b|gloves?", re.I)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": robots.USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def page_url(path, start):
    return BASE + path + (f"?start={start}&sz={PAGE_SIZE}" if start else "")


def _text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).strip()


def parse_tiles(page):
    """[(pid, name, style, sale, regular, url, image)] for each product tile."""
    tiles = []
    for block in re.split(r'<div class="product-item ', page)[1:]:
        link = re.search(r'href="(/us/en/products/[^"]*?-(\d+)\.html)"', block)
        name = re.search(r'class="product-item__line[^"]*">(.*?)</span>', block, re.S)
        if not link or not name:
            continue
        style = re.search(r'class="product-item__style[^"]*">(.*?)</span>', block, re.S)
        sale = re.search(r'itemprop="price"\s+content="([\d.]+)"', block)
        regular = re.search(r'class="strike-through list[^"]*"\s+contentprice="([\d.]+)"', block)
        image = re.search(r'<img class="tile-image[^"]*" src="([^"]+)"', block)
        tiles.append((
            link.group(2),
            re.sub(r"\s+", " ", _text(name.group(1))),
            _text(style.group(1)) if style else "",
            float(sale.group(1)) if sale else None,
            float(regular.group(1)) if regular else None,
            BASE + link.group(1),
            html.unescape(image.group(1)) if image else "",
        ))
    return tiles


def result_count(page):
    m = re.search(r'"searchNbResult"\s*:\s*(\d+)', page)
    return int(m.group(1)) if m else None


def to_offer(tile):
    pid, name, style, sale, regular, url, image = tile
    if not sale or not regular or regular <= sale or _NOT_BAGS.search(name):
        return None
    color, _, material = style.partition(" - ")
    return Offer(
        store="Longchamp",
        brand="Longchamp",
        title=name,
        url=url,
        image=image,
        category=classify(name),
        material=material_of(f"{name} {material}"),
        collection="",
        price=sale,
        was=regular,
        colors=[color.strip().title()] if color.strip() else [],
        in_stock=True,  # sale tiles list only available colors
        key=f"{DOMAIN}:{pid}",
    )


def scrape(fetch=_get, sleep=time.sleep):
    rules = robots.Robots(fetch(BASE + "/robots.txt"))
    tiles, requests = {}, 0
    for path in SECTIONS:
        start = 0
        for _ in range(MAX_PAGES_PER_SECTION):
            url = page_url(path, start)
            if not rules.allowed(robots.path_of(url)):
                raise StoreBlocked(f"robots.txt disallows {url}")
            sleep(DELAY)
            requests += 1
            page = fetch(url)
            found = parse_tiles(page)
            for tile in found:
                tiles.setdefault(tile[0], tile)
            total = result_count(page)
            start += PAGE_SIZE
            if not found or total is None or start >= total:
                break
    if not tiles:
        raise RuntimeError("no product tiles found; the page layout may have changed")
    logger.info("Longchamp: %d tiles in %d requests", len(tiles), requests)
    return [o for o in (to_offer(t) for t in tiles.values()) if o]


@dataclass(frozen=True)
class LongchampStore:
    name: str = "Longchamp"
    domain: str = DOMAIN

    def scrape(self):
        return scrape()


STORE = LongchampStore()


def preview():
    import collections

    from filters import keep

    logging.basicConfig(level=logging.INFO)
    offers = scrape()
    kept = [o for o in offers if keep(o)]
    print(f"Longchamp: {len(offers)} marked down, {len(kept)} pass the filters")
    print("Categories:", collections.Counter(o.category for o in kept).most_common())
    print("Materials:", collections.Counter(o.material for o in kept).most_common())
    print("Other:", [o.title for o in kept if o.category == "Other"][:15])
    for o in sorted(kept, key=lambda o: -o.pct_off)[:6]:
        print(f"  {o.pct_off:>3}% off  ${o.price:>7.2f} (was ${o.was:.2f})  {o.category:<16} {o.title} ({', '.join(o.colors)})")


if __name__ == "__main__":
    preview()

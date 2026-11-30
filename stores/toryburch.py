"""Tory Burch (toryburch.com): sale handbags and wallets, from its sale pages.

Not Shopify. Each sale page is a Next.js page whose data (``self.__next_f``
pushes) holds the product grid: ``{"products": [...], "total": N,
"filters": {"availableFilters": [...]}}``. A page shows at most 50
products and ignores page parameters, so the scraper narrows with the
store's own filters (``prefn1=c_productClass&prefv1=Tote Bags``) until
each page holds everything it matches, splitting a type by color when it
still has more than 50.

Each color ("swatch") carries ``price: {"type": "Sale", "min": sale,
"max": regular}`` and ``soldOut``; one offer per product is its cheapest
in-stock marked-down color.

robots.txt (2026-11-30) disallows only ``/*?q=*`` and favorites for all
crawlers, so these filter URLs are allowed. ``python -m stores.toryburch``
previews a live run.
"""

import json
import logging
import re
import time
import urllib.request
from dataclasses import dataclass
from urllib.parse import quote

import robots
from categories import material_of
from stores.base import Offer
from stores.shopify import StoreBlocked

logger = logging.getLogger("stores.toryburch")

DOMAIN = "www.toryburch.com"
BASE = f"https://{DOMAIN}"
PAGE_SIZE = 50  # products a sale page shows
DELAY = 3.0  # seconds between requests
TIMEOUT = 30
MAX_REQUESTS = 60  # per run, a safety stop

# (sale section path, fixed filters, facets to split by in order)
SECTIONS = (
    ("/en-us/sale/handbags/", (), ("c_productClass", "c_colorGroup")),
    ("/en-us/sale/accessories/", (("c_productDepartment", "Wallets"),), ("c_productClass", "c_colorGroup")),
)

CLASSES = {
    "tote bags": "Tote",
    "crossbody bags": "Crossbody",
    "shoulder bags": "Shoulder & Hobo",
    "hobo bags": "Shoulder & Hobo",
    "satchels": "Satchel",
    "clutches": "Clutch & Evening",
    "evening bags": "Clutch & Evening",
    "backpacks": "Backpack",
    "belt bags": "Belt Bag",
    "travel bags": "Travel",
    "mini bags": "Crossbody",
    "wallets": "Wallet",
    "card cases": "Wallet",
    "coin purses": "Wallet",
    "wristlets": "Wristlet",
}


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": robots.USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def page_url(path, filters):
    query = "&".join(f"prefn{i}={quote(k)}&prefv{i}={quote(v)}" for i, (k, v) in enumerate(filters, 1))
    return BASE + path + (f"?{query}" if query else "")


def grid_from_html(page):
    """The product grid embedded in a sale page, or None."""
    decoder = json.JSONDecoder()
    flight = []
    for m in re.finditer(r"self\.__next_f\.push\(", page):
        try:
            chunk, _ = decoder.raw_decode(page, m.end())
        except ValueError:
            continue
        if len(chunk) > 1 and isinstance(chunk[1], str):
            flight.append(chunk[1])
    data = "".join(flight)
    for m in re.finditer(r'\{"products"\s*:\s*\[', data):
        try:
            obj, _ = decoder.raw_decode(data, m.start())
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("total"), int):
            return obj
    return None


def _facet_values(grid, facet):
    for f in (grid.get("filters") or {}).get("availableFilters", []):
        if f.get("id") == facet:
            return [v["id"] for v in f.get("values", []) if v.get("id")]
    return []


def _merge(found, product):
    """Add a product, or the colors a repeat tile adds to one already found."""
    have = found.get(product["id"])
    if have is None:
        found[product["id"]] = dict(product, swatches=list(product.get("swatches") or []))
        return
    seen = {s.get("_id") for s in have["swatches"]}
    have["swatches"].extend(s for s in product.get("swatches") or [] if s.get("_id") not in seen)


class _Reader:
    def __init__(self, fetch, sleep):
        self.fetch, self.sleep, self.requests = fetch, sleep, 0
        self.rules = robots.Robots(fetch(BASE + "/robots.txt"))

    def grid(self, url):
        if not self.rules.allowed(robots.path_of(url)):
            raise StoreBlocked(f"robots.txt disallows {url}")
        if self.requests >= MAX_REQUESTS:
            raise RuntimeError(f"stopped after {MAX_REQUESTS} requests")
        self.sleep(DELAY)
        self.requests += 1
        grid = grid_from_html(self.fetch(url))
        if grid is None:
            raise RuntimeError(f"no product data on {url}; the page layout may have changed")
        return grid

    def collect(self, path, filters, splits, found):
        """Every product a filtered sale page matches, narrowing as needed."""
        grid = self.grid(page_url(path, filters))
        for p in grid["products"]:
            _merge(found, p)
        # "total" counts grid tiles; a product can fill several (one per
        # color group), so a page is complete when it shows every tile.
        if len(grid["products"]) >= grid["total"]:
            return
        if not splits:
            logger.warning("%s %s: %d of %d products; no filter left to narrow by", path, filters, len(grid["products"]), grid["total"])
            return
        facet, rest = splits[0], splits[1:]
        for value in _facet_values(grid, facet):
            self.collect(path, filters + ((facet, value),), rest, found)


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def to_offer(product):
    """One offer per product: its cheapest in-stock marked-down color."""
    marked = []
    for s in product.get("swatches") or []:
        price = s.get("price") or {}
        sale, regular = price.get("min"), price.get("max")
        if price.get("type") != "Sale" or not sale or not regular or regular <= sale:
            continue
        marked.append((float(sale), float(regular), s))
    if not marked:
        return None
    in_stock = [m for m in marked if not m[2].get("soldOut")]
    pool = in_stock or marked
    sale, regular, best = min(pool, key=lambda m: (m[0], -m[1]))
    name = product.get("name", "").strip()
    image_code = (best.get("images") or [""])[0]
    image = f"https://s7.toryburch.com/is/image/ToryBurch/style/{_slug(name)}-angle.{image_code}.grid-374x425.jpg" if image_code else ""
    product_class = (product.get("productClassName") or "").strip().lower()
    material = product.get("consolidatedGroupValue") if product.get("consolidatedGroupName") == "Material" else ""
    return Offer(
        store="Tory Burch",
        brand=product.get("brand") or "Tory Burch",
        title=name,
        url=f"{BASE}/en-us/{product.get('staticURL', '').strip('/')}/{product['id']}.html?color={best.get('colorNumber', '')}",
        image=image,
        category=CLASSES.get(product_class, "Other"),
        material=material if material in ("Leather", "Fabric") else material_of(name, (), _plain(best.get("shortDescription"))),
        collection="",
        price=sale,
        was=regular,
        colors=sorted({m[2].get("colorName", "") for m in pool if m[0] == sale} - {""}),
        in_stock=bool(in_stock),
        key=f"{DOMAIN}:{product['id']}",
    )


def scrape(fetch=_get, sleep=time.sleep):
    reader = _Reader(fetch, sleep)
    found = {}
    for path, fixed, splits in SECTIONS:
        reader.collect(path, fixed, splits, found)
    logger.info("Tory Burch: %d products in %d requests", len(found), reader.requests)
    return [o for o in (to_offer(p) for p in found.values()) if o]


@dataclass(frozen=True)
class ToryBurchStore:
    name: str = "Tory Burch"
    domain: str = DOMAIN

    def scrape(self):
        return scrape()


STORE = ToryBurchStore()


def preview():
    import collections

    from filters import keep

    logging.basicConfig(level=logging.INFO)
    offers = scrape()
    kept = [o for o in offers if keep(o)]
    print(f"Tory Burch: {len(offers)} marked down, {len(kept)} pass the filters")
    print("Categories:", collections.Counter(o.category for o in kept).most_common())
    print("Materials:", collections.Counter(o.material for o in kept).most_common())
    for o in sorted(kept, key=lambda o: -o.pct_off)[:8]:
        print(f"  {o.pct_off:>3}% off  ${o.price:>7.2f} (was ${o.was:.2f})  {o.category:<16} {o.title}  {o.url}")


if __name__ == "__main__":
    preview()

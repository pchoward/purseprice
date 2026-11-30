"""Any Shopify store's sale listings, from its public ``products.json`` feed.

A store is a ``ShopifyStore``: a name, a domain, and the feed path to read
(a sale collection, or the whole catalog). Everything else is shared:

* The feed is read one page at a time (``limit=250&page=N``), with a pause
  between pages, until a page is empty or short. Pages never use
  ``sort_by`` or filter parameters, which Shopify's robots.txt disallows.
* robots.txt is read once per run and every feed URL is checked against
  the rules for PursePriceBot (``robots.py``).
* A variant counts as marked down only when ``compare_at_price`` is above
  ``price``. Each product becomes one offer: its cheapest marked-down
  variant, plus the list of colors at that markdown.

``python -m stores.<store>`` previews a live run and writes nothing.
"""

import html
import json
import logging
import re
import time
import urllib.request
from dataclasses import dataclass, field

import robots
from categories import classify, licensed_collection, material_of
from stores.base import Offer

logger = logging.getLogger("stores.shopify")

PAGE_LIMIT = 250
# A page this short is the feed's last. Shopify sometimes returns a nearly
# full page (249) before the end, so a page just under the limit is not.
LAST_PAGE_UNDER = PAGE_LIMIT * 4 // 5
MAX_PAGES = 40
PAGE_DELAY = 1.5  # seconds between page requests
TIMEOUT = 30
# An honest, identifiable agent; bot.html explains it (owner, 2026-11-30).
USER_AGENT = robots.USER_AGENT


SKIP = "skip"


class StoreBlocked(Exception):
    """robots.txt disallows the feed, or the store refused the request."""


@dataclass(frozen=True)
class ShopifyStore:
    name: str  # shown on the page, e.g. "Dooney & Bourke"
    domain: str  # e.g. "www.dooney.com"
    feed_path: str  # e.g. "/collections/sale/products.json" or "/products.json"
    # Vendors to keep (lowercase). Empty keeps every vendor.
    vendors: tuple = ()
    # Vendor names that are the store itself rather than a brand (lowercase),
    # shown as ``default_brand`` instead.
    store_vendors: tuple = ()
    default_brand: str = ""
    # The store's own ``product_type`` labels (lowercase) mapped to a bag
    # category, or to SKIP for goods the site doesn't list. Types not in the
    # map are classified from the title.
    types: dict = field(default_factory=dict)

    def scrape(self):
        return scrape(self)

    def feed_url(self, page):
        return f"https://{self.domain}{self.feed_path}?limit={PAGE_LIMIT}&page={page}"

    def product_url(self, handle, variant_id=None):
        url = f"https://{self.domain}/products/{handle}"
        return f"{url}?variant={variant_id}" if variant_id else url


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/plain,*/*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def _robots(store, fetch=_get):
    return robots.Robots(fetch(f"https://{store.domain}/robots.txt"))


def fetch_products(store, fetch=_get, sleep=time.sleep):
    """Every product in the store's feed, page by page."""
    rules = _robots(store, fetch)
    products = []
    for page in range(1, MAX_PAGES + 1):
        url = store.feed_url(page)
        if not rules.allowed(robots.path_of(url)):
            raise StoreBlocked(f"robots.txt disallows {url}")
        batch = json.loads(fetch(url)).get("products", [])
        products.extend(batch)
        if not batch or len(batch) < LAST_PAGE_UNDER:
            break
        sleep(PAGE_DELAY)
    else:
        logger.warning("%s: stopped at %d pages; the feed may hold more", store.name, MAX_PAGES)
    return products


def _money(value):
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None


def _color(variant):
    for key in ("option1", "option2", "option3"):
        value = (variant.get(key) or "").strip()
        if value and value.lower() != "default title":
            return value
    return ""


def _plain(html_text):
    text = re.sub(r"<[^>]+>", " ", html.unescape(html_text or ""))
    return re.sub(r"\s+", " ", text).strip()


def _image(product, variant):
    featured = variant.get("featured_image") or {}
    if featured.get("src"):
        return featured["src"]
    images = product.get("images") or []
    return images[0]["src"] if images else ""


def to_offer(store, product):
    """One offer for a product, or None when no variant is marked down."""
    vendor = (product.get("vendor") or "").strip()
    if store.vendors and vendor.lower() not in store.vendors:
        return None
    store_type = store.types.get((product.get("product_type") or "").strip().lower())
    if store_type == SKIP:
        return None
    marked = []
    for v in product.get("variants") or []:
        price, was = _money(v.get("price")), _money(v.get("compare_at_price"))
        if price is None or was is None or was <= price:
            continue
        marked.append((price, was, v))
    if not marked:
        return None
    in_stock = [m for m in marked if m[2].get("available")]
    pool = in_stock or marked
    price, was, best = min(pool, key=lambda m: (m[0], -m[1]))
    colors = sorted({_color(m[2]) for m in pool if m[0] == price and _color(m[2])})
    title = (product.get("title") or "").strip()
    tags = product.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    brand = store.default_brand if vendor.lower() in store.store_vendors else vendor
    description = _plain(product.get("body_html"))
    return Offer(
        store=store.name,
        brand=brand or vendor,
        title=title,
        url=store.product_url(product.get("handle", ""), best.get("id")),
        image=_image(product, best),
        category=store_type or classify(title, product.get("product_type") or "", tags, description),
        material=material_of(title, tags, description),
        collection=licensed_collection(title, tags),
        price=price,
        was=was,
        colors=colors,
        in_stock=bool(in_stock),
        key=f"{store.domain}:{product.get('handle', '')}",
    )


def scrape(store, fetch=_get, sleep=time.sleep):
    offers = []
    for product in fetch_products(store, fetch, sleep):
        offer = to_offer(store, product)
        if offer:
            offers.append(offer)
    return offers


def preview(store):
    """Print what a live run would keep; writes nothing."""
    import collections

    from filters import keep

    logging.basicConfig(level=logging.INFO)
    offers = scrape(store)
    kept = [o for o in offers if keep(o)]
    print(f"{store.name}: {len(offers)} marked down, {len(kept)} pass the filters")
    print("Categories:", collections.Counter(o.category for o in kept).most_common())
    print("Brands:", collections.Counter(o.brand for o in kept).most_common(8))
    for o in sorted(kept, key=lambda o: -o.pct_off)[:8]:
        print(f"  {o.pct_off:>3}% off  ${o.price:>7.2f} (was ${o.was:.2f})  {o.category:<12} {o.title}")

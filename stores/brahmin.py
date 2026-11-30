"""Brahmin (brahmin.com), a Shopify store.

Brahmin marks bags down across the catalog during events (Black Friday
2026: about 430 of 655 products at 30% off) and keeps a small
``last-chance`` collection, so the scraper reads the whole catalog
(``/products.json``) and keeps what the store marks down. Its
``product_type`` labels decide the bag type; belts and home goods are
skipped. robots.txt allows the feed for PursePriceBot; it blocks only AI
crawlers (GPTBot, ClaudeBot), which don't apply (2026-11-30).
"""

from stores.shopify import SKIP, ShopifyStore, preview

TYPES = {
    "satchel": "Satchel",
    "crossbody": "Crossbody",
    "shoulder": "Shoulder & Hobo",
    "wallet": "Wallet",
    "slg": "Wallet",
    "tote": "Tote",
    "bucket": "Tote",
    "carryall": "Tote",
    "clutch": "Clutch & Evening",
    "travel": "Travel",
    "backpacks": "Backpack",
    "belt bags": "Belt Bag",
    "clip-on accessories": "Accessory",
    # "accessories" mixes wallets, pouches and charms: left to the title rules.
    "charms": "Accessory",
    "belts": SKIP,
    "home": SKIP,
    "gift card": SKIP,
    "leather care": SKIP,
}

STORE = ShopifyStore(
    name="Brahmin",
    domain="brahmin.com",
    feed_path="/products.json",
    store_vendors=("brahmin",),  # the feed says "BRAHMIN"
    default_brand="Brahmin",
    types=TYPES,
)

if __name__ == "__main__":
    preview(STORE)

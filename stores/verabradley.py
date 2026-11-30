"""Vera Bradley (verabradley.com), a Shopify store.

Its clearance collection ``/collections/clearance`` holds the marked-down
items (about 870 products in November 2026). Its ``product_type`` labels are
reliable, so they decide the bag type, and the store's eyewear, jewelry,
sleepwear, home, stationery, shoes and luggage are skipped. robots.txt
allows the feed and has no rules for Anthropic's crawlers (2026-11-30).
"""

from stores.shopify import SKIP, ShopifyStore, preview

TYPES = {
    "crossbodies": "Crossbody",
    "backpacks": "Backpack",
    "totes": "Tote",
    "wallets": "Wallet",
    "satchels": "Satchel",
    "shoulder bags": "Shoulder & Hobo",
    "travel bags": "Travel",
    "wristlets": "Wristlet",
    "belt bags": "Belt Bag",
    "clutches": "Clutch & Evening",
    "ids/keychains": "Accessory",
    "cosmetics": "Accessory",
    "other handbag accessories": "Accessory",
    "baby bags": "Tote",
}
for skipped in (
    "eyewear", "other home", "textiles", "sleepwear", "travel/packing accessories", "rolling luggage",
    "paper stationery", "non-paper stationery", "other tech accessories", "laptop/tablet accessories",
    "footwear", "other fashion accessories", "necklaces", "rings", "earrings", "bracelets", "lunch bags",
    "apparel", "outerwear", "loungewear", "home decor", "blankets", "pet",
):
    TYPES[skipped] = SKIP

STORE = ShopifyStore(
    name="Vera Bradley",
    domain="verabradley.com",
    feed_path="/collections/clearance/products.json",
    types=TYPES,
)

if __name__ == "__main__":
    preview(STORE)

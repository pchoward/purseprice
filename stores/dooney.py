"""Dooney & Bourke (dooney.com), a Shopify store.

Its sale collection ``/collections/sale`` holds every marked-down item
(about 1,250 products in November 2026: bags and small leather goods,
including the NFL, MLB and college lines).
"""

from stores.shopify import ShopifyStore, preview

STORE = ShopifyStore(
    name="Dooney & Bourke",
    domain="www.dooney.com",
    feed_path="/collections/sale/products.json",
)

if __name__ == "__main__":
    preview(STORE)

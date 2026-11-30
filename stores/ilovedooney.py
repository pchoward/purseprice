"""ILoveDooney (ilovedooney.com), Dooney & Bourke's own outlet shop, on Shopify.

Its sale collections come and go with each event ("cyber-monday-sale",
"autumn-sale", ...), so the scraper reads the whole catalog
(``/products.json``, about 3,000 products) and keeps what the store marks
down. Some products list the vendor "ILoveDooney"; they are Dooney bags.
"""

from stores.shopify import ShopifyStore, preview

STORE = ShopifyStore(
    name="ILoveDooney",
    domain="www.ilovedooney.com",
    feed_path="/products.json",
    store_vendors=("ilovedooney",),
    default_brand="Dooney & Bourke",
)

if __name__ == "__main__":
    preview(STORE)

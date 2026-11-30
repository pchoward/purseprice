import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

import categories
import filters
import history
import page
import scraper
from stores import shopify
from stores.base import Offer
from stores.ilovedooney import STORE as ILOVEDOONEY

STORE = shopify.ShopifyStore(name="Test Shop", domain="www.example.com", feed_path="/collections/sale/products.json")


def variant(vid, price, was, color="Black", available=True):
    return {"id": vid, "price": price, "compare_at_price": was, "option1": color, "available": available}


def product(title="Florentine Domed Satchel", variants=None, vendor="Dooney & Bourke", tags=("Bags", "Leather"), body=""):
    return {"title": title, "handle": "florentine-domed-satchel", "vendor": vendor, "product_type": "",
            "tags": list(tags), "body_html": body, "images": [{"src": "https://cdn.shopify.com/a.jpg"}],
            "variants": variants if variants is not None else [variant(1, "198.00", "398.00")]}


def offer(**kw):
    base = dict(store="Test Shop", brand="Dooney & Bourke", title="Florentine Domed Satchel", url="u", image="",
                category="Satchel", material="Leather", collection="", price=100.0, was=200.0, key="k")
    base.update(kw)
    return Offer(**base)


class ToOfferTest(unittest.TestCase):
    def test_marked_down_variant_becomes_offer(self):
        o = shopify.to_offer(STORE, product())
        self.assertEqual((o.price, o.was, o.pct_off), (198.0, 398.0, 50))
        self.assertEqual(o.url, "https://www.example.com/products/florentine-domed-satchel?variant=1")
        self.assertEqual((o.category, o.material), ("Satchel", "Leather"))

    def test_no_markdown_is_skipped(self):
        self.assertIsNone(shopify.to_offer(STORE, product(variants=[variant(1, "198.00", None), variant(2, "198.00", "198.00")])))

    def test_cheapest_in_stock_variant_wins_and_colors_collected(self):
        o = shopify.to_offer(STORE, product(variants=[
            variant(1, "150.00", "398.00", "Red", available=False),
            variant(2, "198.00", "398.00", "Black"),
            variant(3, "198.00", "398.00", "Navy"),
        ]))
        self.assertEqual(o.price, 198.0)
        self.assertEqual(o.colors, ["Black", "Navy"])
        self.assertTrue(o.in_stock)

    def test_all_sold_out_is_kept_as_sold_out(self):
        o = shopify.to_offer(STORE, product(variants=[variant(1, "150.00", "398.00", available=False)]))
        self.assertFalse(o.in_stock)

    def test_store_vendor_becomes_brand(self):
        o = shopify.to_offer(ILOVEDOONEY, product(vendor="ILoveDooney"))
        self.assertEqual(o.brand, "Dooney & Bourke")


class StoreTypesTest(unittest.TestCase):
    def test_store_types_decide_category_and_skip(self):
        from stores.verabradley import STORE as VB

        bag = product(title="Miller Bag")
        bag["product_type"] = "Crossbodies"
        self.assertEqual(shopify.to_offer(VB, bag).category, "Crossbody")
        glasses = product(title="Sunglasses")
        glasses["product_type"] = "Eyewear"
        self.assertIsNone(shopify.to_offer(VB, glasses))
        unknown = product(title="Florentine Domed Satchel")
        unknown["product_type"] = "Something New"
        self.assertEqual(shopify.to_offer(VB, unknown).category, "Satchel")


class BrahminTest(unittest.TestCase):
    def setUp(self):
        from stores.brahmin import STORE
        self.store = STORE

    def make(self, title, ptype, body=""):
        p = product(title=title, vendor="BRAHMIN", tags=("Collection Name:Melbourne",), body=body)
        p["product_type"] = ptype
        return shopify.to_offer(self.store, p)

    def test_types(self):
        self.assertEqual(self.make("Mona", "TOTE").category, "Tote")
        self.assertEqual(self.make("Ady Wallet", "ACCESSORIES").category, "Wallet")
        self.assertEqual(self.make("Snow Owl Hangoff", "ACCESSORIES").category, "Accessory")
        self.assertIsNone(self.make("Medium Gold Buckle Belt", "BELTS"))

    def test_material_from_description(self):
        self.assertEqual(self.make("Mona", "TOTE", "<p>Featured in Anchor Alba, a flat croc in navy.</p>").material, "Leather")
        self.assertEqual(self.make("Mona", "TOTE", "Quilted nylon with leather trim.").material, "Fabric")


class FetchTest(unittest.TestCase):
    def test_pages_until_short_page_and_respects_robots(self):
        calls = []

        def fetch(url):
            calls.append(url)
            if url.endswith("robots.txt"):
                return "User-agent: *\nDisallow: /collections/*sort_by*\n"
            page_no = int(url.rsplit("page=", 1)[1])
            # 249 is "nearly full": Shopify returns that mid-feed sometimes.
            n = {1: 250, 2: 249, 3: 10}[page_no]
            return json.dumps({"products": [product()] * n})

        products = shopify.fetch_products(STORE, fetch=fetch, sleep=lambda s: None)
        self.assertEqual(len(products), 509)
        self.assertEqual(len(calls), 4)
        self.assertNotIn("sort_by", "".join(calls))

    def test_robots_disallow_blocks(self):
        def fetch(url):
            return "User-agent: *\nDisallow: /collections/\n" if url.endswith("robots.txt") else "{}"

        with self.assertRaises(shopify.StoreBlocked):
            shopify.fetch_products(STORE, fetch=fetch, sleep=lambda s: None)


class CategoryTest(unittest.TestCase):
    def test_titles(self):
        cases = {
            "Florentine Continental Clutch": "Wallet",
            "Hydrangea Basketweave Crossbody Pouchette": "Crossbody",
            "Pebble Grain Small Hobo": "Shoulder & Hobo",
            "Nylon Weekender": "Travel",
            "Large Zip Around Wristlet": "Wallet",
            "Medium Wristlet": "Wristlet",
            "Saffiano Barlow": "Satchel",
            "Leather Bag Strap": "Accessory",
        }
        for title, expected in cases.items():
            self.assertEqual(categories.classify(title), expected, title)

    def test_strap_lengths_decide_unnamed_models(self):
        self.assertEqual(categories.classify("Alto Fernanda", description='Shoulder strap drop length 21". Handle drop length 6".'), "Satchel")
        self.assertEqual(categories.classify("Alto Liana", description='Strap drop length 23.5". Lined.'), "Crossbody")
        self.assertEqual(categories.classify("Tartan Victoria", description='Handle drop length 9". Red lining.'), "Shoulder & Hobo")
        self.assertEqual(categories.classify("Mystery"), "Other")

    def test_licensed_lines(self):
        self.assertEqual(categories.licensed_collection("NFL Chiefs Izzy Bag"), "NFL")
        self.assertEqual(categories.licensed_collection("MLB Yankees Bailey Bag"), "MLB")
        self.assertEqual(categories.licensed_collection("Collegiate Ohio State University Bailey Bag"), "Collegiate")
        self.assertEqual(categories.licensed_collection("Florentine Domed Satchel"), "")


class FilterTest(unittest.TestCase):
    def test_minimum_discount(self):
        self.assertTrue(filters.keep(offer(price=150, was=200)))  # 25%
        self.assertTrue(filters.keep(offer(price=176, was=200)))  # 12%
        self.assertFalse(filters.keep(offer(price=190, was=200)))  # 5%

    def test_new_bags_only(self):
        self.assertFalse(filters.keep(offer(title="Pre-Loved Florentine Domed Satchel")))
        self.assertFalse(filters.keep(offer(title="Pre-Owned Satchel")))

    def test_not_bags(self):
        for title in ("Regatta Women's Boat Shoe", "Explorer Sport Watch", "Alto Catch All Tray"):
            self.assertFalse(filters.keep(offer(title=title)), title)
        self.assertTrue(filters.keep(offer(title="Turnlock Key Fob", category="Accessory")))


class HistoryTest(unittest.TestCase):
    def test_new_drop_and_lowest(self):
        h = {}
        b = history.update(h, [offer(price=150)], "2026-11-01")
        self.assertTrue(b["k"]["new"])
        history.update(h, [offer(price=160)], "2026-11-02")
        b = history.update(h, [offer(price=140)], "2026-11-03")
        self.assertFalse(b["k"]["new"])
        self.assertTrue(b["k"]["drop"])
        self.assertEqual(b["k"]["prev"], 160)
        self.assertTrue(b["k"]["lowest"])
        self.assertEqual(len(h["k"]["points"]), 3)

    def test_same_day_rerun_replaces_point(self):
        h = {}
        history.update(h, [offer(price=150)], "2026-11-01")
        history.update(h, [offer(price=145)], "2026-11-01")
        self.assertEqual(h["k"]["points"], [["2026-11-01", 145]])

    def test_prune(self):
        h = {"old": {"first_seen": "2026-01-01", "last_seen": "2026-01-01", "points": []}}
        history.prune(h, "2026-11-30")
        self.assertEqual(h, {})


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        for name in ("DATA", "OFFERS", "HISTORY", "HEALTH"):
            path = getattr(scraper, name)
            patched = self.tmp if name == "DATA" else os.path.join(self.tmp, os.path.basename(path))
            p = mock.patch.object(scraper, name, patched)
            p.start()
            self.addCleanup(p.stop)

    def test_failed_store_keeps_last_offers(self):
        good = shopify.ShopifyStore("Good", "good.example", "/products.json")
        bad = shopify.ShopifyStore("Bad", "bad.example", "/products.json")
        now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        first = {"Good": [offer(store="Good", key="g")], "Bad": [offer(store="Bad", key="b")]}
        scraper.run([good, bad], scrape=lambda s: first[s.name], now=now)

        def second(store):
            if store.name == "Bad":
                raise shopify.StoreBlocked("403")
            return [offer(store="Good", key="g", price=90)]

        result, health = scraper.run([good, bad], scrape=second, now=now)
        self.assertFalse(health["Bad"]["ok"])
        keys = {r["key"]: r for r in result["offers"]}
        self.assertTrue(keys["b"]["stale"])
        self.assertEqual(keys["g"]["price"], 90)

        html_text = page.render(result, health)
        self.assertIn("Couldn't refresh Bad today", html_text)
        self.assertNotIn("</script><script>", html_text.split('id="data"')[1].split("</script>")[0])


class PageTest(unittest.TestCase):
    def test_embedded_json_cannot_close_script(self):
        result = {"generated_at": "2026-11-30T12:00:00+00:00", "offers": [dict(offer(title="</script><b>x").to_dict())]}
        text = page.render(result, {})
        data = text.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(data)["offers"][0]["title"], "</script><b>x")


if __name__ == "__main__":
    unittest.main()

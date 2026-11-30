import json
import unittest

from stores import toryburch
from stores.shopify import StoreBlocked


def swatch(color, number, sale, regular, sold_out=False, kind="Sale"):
    return {"_id": f"1-{number}", "colorNumber": number, "colorName": color, "images": [f"TB_1_{number}_SLANG"],
            "price": {"type": kind, "min": sale, "max": regular}, "soldOut": sold_out,
            "shortDescription": "<p>Made of pebbled leather.</p>"}


def product(pid="1", name="Perry Shoulder Bag", cls="Shoulder Bags", swatches=None):
    return {"id": pid, "name": name, "brand": "Tory Burch", "staticURL": "handbags/shoulder-bags/perry-shoulder-bag",
            "productClassName": cls, "swatches": swatches or [swatch("Black", "001", 229, 400)]}


def page(products, total=None, filters=()):
    grid = {"products": products, "total": len(products) if total is None else total,
            "filters": {"availableFilters": [{"id": fid, "values": [{"id": v} for v in vals]} for fid, vals in filters]}}
    flight = '3c:["$","$L2f",null,{"pageData":' + json.dumps(grid) + "}]"
    return "<html><script>self.__next_f.push(" + json.dumps([1, flight]) + ")</script></html>"


class GridTest(unittest.TestCase):
    def test_reads_grid_from_next_flight_data(self):
        grid = toryburch.grid_from_html(page([product()], total=7))
        self.assertEqual(grid["total"], 7)
        self.assertEqual(grid["products"][0]["name"], "Perry Shoulder Bag")

    def test_no_grid(self):
        self.assertIsNone(toryburch.grid_from_html("<html>nothing</html>"))


class OfferTest(unittest.TestCase):
    def test_offer_fields(self):
        o = toryburch.to_offer(product())
        self.assertEqual((o.price, o.was, o.pct_off), (229.0, 400.0, 43))
        self.assertEqual(o.category, "Shoulder & Hobo")
        self.assertEqual(o.material, "Leather")
        self.assertEqual(o.url, "https://www.toryburch.com/en-us/handbags/shoulder-bags/perry-shoulder-bag/1.html?color=001")
        self.assertEqual(o.image, "https://s7.toryburch.com/is/image/ToryBurch/style/perry-shoulder-bag-angle.TB_1_001_SLANG.grid-374x425.jpg")

    def test_cheapest_in_stock_color_and_non_sale_ignored(self):
        o = toryburch.to_offer(product(swatches=[
            swatch("Red", "600", 199, 400, sold_out=True),
            swatch("Black", "001", 229, 400),
            swatch("Navy", "405", 229, 400),
            swatch("Cream", "122", 400, 400, kind="Standard"),
        ]))
        self.assertEqual(o.price, 229.0)
        self.assertEqual(o.colors, ["Black", "Navy"])
        self.assertTrue(o.in_stock)

    def test_not_marked_down(self):
        self.assertIsNone(toryburch.to_offer(product(swatches=[swatch("Black", "001", 400, 400, kind="Standard")])))


class CollectTest(unittest.TestCase):
    def test_narrows_by_type_then_color_and_merges_repeats(self):
        bags = [product(str(i), f"Bag {i}", "Crossbody Bags") for i in range(60)]
        pages = {
            "https://www.toryburch.com/robots.txt": "User-agent: *\nDisallow: /*?q=*\n",
            toryburch.page_url("/en-us/sale/handbags/", ()): page(bags[:50], total=61, filters=[("c_productClass", ["Crossbody Bags"])]),
            toryburch.page_url("/en-us/sale/handbags/", (("c_productClass", "Crossbody Bags"),)):
                page(bags[:50], total=61, filters=[("c_colorGroup", ["Black", "Blue"])]),
            toryburch.page_url("/en-us/sale/handbags/", (("c_productClass", "Crossbody Bags"), ("c_colorGroup", "Black"))): page(bags[:40]),
            toryburch.page_url("/en-us/sale/handbags/", (("c_productClass", "Crossbody Bags"), ("c_colorGroup", "Blue"))):
                page(bags[40:] + [product("0", "Bag 0", "Crossbody Bags", [swatch("Blue", "405", 229, 400)])]),
            toryburch.page_url("/en-us/sale/accessories/", (("c_productDepartment", "Wallets"),)): page([]),
        }
        requested = []

        def fetch(url):
            requested.append(url)
            return pages[url]

        offers = toryburch.scrape(fetch=fetch, sleep=lambda s: None)
        self.assertEqual(len(offers), 60)
        bag0 = next(o for o in offers if o.title == "Bag 0")
        self.assertEqual(bag0.colors, ["Black", "Blue"])  # colors merged from both tiles
        self.assertTrue(all("q=" not in u for u in requested))
        self.assertIn("prefn1=c_productClass&prefv1=Crossbody%20Bags&prefn2=c_colorGroup&prefv2=Blue", " ".join(requested))

    def test_robots_disallow_stops(self):
        def fetch(url):
            return "User-agent: *\nDisallow: /en-us/sale/\n" if url.endswith("robots.txt") else page([])

        with self.assertRaises(StoreBlocked):
            toryburch.scrape(fetch=fetch, sleep=lambda s: None)


if __name__ == "__main__":
    unittest.main()

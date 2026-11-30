import unittest

from discovery import endpoints
from discovery.probe import Response

HOME = '<a href="/legal/terms-of-use">Terms of Use</a> <a href="/sale">Sale</a>'
FILLER = " These Terms of Use govern your use of the site. " * 120
TERMS_OK = "<p>" + FILLER + "Our site may use robots.txt to guide search engines.</p>"
TERMS_NO = "<p>" + FILLER + "You agree not to use any robot, spider, scraper or other automated means to access the Site.</p>"
TERMS_6PM = ("<p>" + FILLER + "This license does not include any resale or commercial use of this site or its contents; "
             "or any use of data mining, robots (bots), or similar data gathering and extraction tools.</p>")
PAGE = """<script type="application/ld+json">{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":1}]}</script>
<div data-pid="A1"><span class="strike-through list" contentprice="300">$300</span><span itemprop="price" content="150">$150</span>
<a href="/sale/bags/?start=48&sz=48">Next</a></div><span>135 Items</span>"""


def site(terms, robots_txt="User-agent: *\\nDisallow: /search\\n"):
    pages = {
        "https://shop.example/robots.txt": Response("r", 200, {}, robots_txt.replace("\\\\n", "\\n")),
        "https://shop.example/": Response("h", 200, {}, HOME),
        "https://shop.example/legal/terms-of-use": Response("t", 200, {}, terms),
        "https://shop.example/sale/bags/": Response("p", 200, {}, PAGE),
    }
    requested = []

    def get(url):
        requested.append(url)
        return pages.get(url, Response(url, 404, {}, ""))

    return get, requested


class EndpointTest(unittest.TestCase):
    def test_measures_an_allowed_endpoint(self):
        get, requested = site(TERMS_OK)
        r = endpoints.probe_endpoint({"store": "Shop", "url": "https://shop.example/sale/bags/"}, get=get)
        self.assertEqual(r["terms"], "silent")
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["products"]["product tiles (data ids)"], 1)
        self.assertEqual(r["products"]["reported total"], 135)
        self.assertIn("struck-through price in HTML", r["analysis"]["regular price"])
        self.assertEqual(r["pagination"], {"start": "allowed", "sz": "allowed"})
        self.assertIn("HTML tile parser", r["recommendation"])

    def test_terms_prohibiting_automation_skip_the_endpoint(self):
        get, requested = site(TERMS_NO)
        r = endpoints.probe_endpoint({"store": "Shop", "url": "https://shop.example/sale/bags/"}, get=get)
        self.assertEqual(r["terms"], "prohibits")
        self.assertNotIn("https://shop.example/sale/bags/", requested)
        self.assertIn("automated means", r["terms_clauses"][0])
        self.assertIn("Not requested", r["recommendation"])

    def test_license_does_not_include_robots_is_a_prohibition(self):
        get, requested = site(TERMS_6PM)
        r = endpoints.probe_endpoint({"store": "Shop", "url": "https://shop.example/sale/bags/"}, get=get)
        self.assertEqual(r["terms"], "prohibits")
        self.assertNotIn("https://shop.example/sale/bags/", requested)

    def test_a_short_or_unrelated_page_is_not_read_as_terms(self):
        get, requested = site("<p>Shipping terms: orders ship in 2 days.</p>")
        r = endpoints.probe_endpoint({"store": "Shop", "url": "https://shop.example/sale/bags/"}, get=get)
        self.assertEqual(r["terms"], "unreadable")
        self.assertNotIn("https://shop.example/sale/bags/", requested)

    def test_robots_disallow_skips(self):
        get, requested = site(TERMS_OK, "User-agent: *\nDisallow: /sale/\n")
        r = endpoints.probe_endpoint({"store": "Shop", "url": "https://shop.example/sale/bags/"}, get=get)
        self.assertNotIn("https://shop.example/sale/bags/", requested)
        self.assertIn("robots.txt", r["recommendation"])

    def test_bot_protected_home_means_not_requested(self):
        wall = Response("w", 403, {"Server": "AkamaiGHost"}, "<TITLE>Access Denied</TITLE>")
        r = endpoints.probe_endpoint({"store": "Wall", "url": "https://wall.example/sale"},
                                     get=lambda u: Response(u, 200, {}, "User-agent: *\nDisallow:\n") if u.endswith("robots.txt") else wall)
        self.assertEqual(r["protection"], "Akamai")
        self.assertIn("Not requested", r["recommendation"])

    def test_cookie_sentence_with_not_is_not_a_prohibition(self):
        self.assertIsNone(endpoints.PROHIBITION.search("Robots.txt is not used for cookies"))
        self.assertTrue(endpoints.PROHIBITION.search("You may not use any robot or spider"))


if __name__ == "__main__":
    unittest.main()

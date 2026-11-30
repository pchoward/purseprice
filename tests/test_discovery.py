import json
import unittest

import robots
from discovery import probe

SHOPIFY_LIKE = """
User-agent: *
Disallow: /admin
Disallow: /collections/*sort_by*
Disallow: /*?*oseid=*
Allow: /collections/sale/products.json$

User-agent: ClaudeBot
Disallow: /

User-agent: GPTBot
Disallow: /checkout

Sitemap: https://shop.example/sitemap.xml
"""


class RobotsTest(unittest.TestCase):
    def setUp(self):
        self.r = robots.Robots(SHOPIFY_LIKE)

    def test_star_group_applies_to_pursepricebot(self):
        self.assertTrue(self.r.allowed("/collections/sale/products.json?limit=250&page=1"))
        self.assertFalse(self.r.allowed("/admin/settings"))

    def test_wildcards(self):
        self.assertFalse(self.r.allowed("/collections/sale?sort_by=price"))
        self.assertFalse(self.r.allowed("/products/x?a=1&oseid=2"))

    def test_ai_only_groups_do_not_apply_to_us_but_are_reported(self):
        self.assertFalse(self.r.allowed("/", token="ClaudeBot"))
        self.assertTrue(self.r.allowed("/"))
        self.assertEqual(self.r.ai_rules(), {"ClaudeBot": "blocks everything", "GPTBot": "partial"})
        self.assertEqual(self.r.sitemaps, ["https://shop.example/sitemap.xml"])

    def test_group_naming_us_wins(self):
        r = robots.Robots("User-agent: *\nDisallow: /\n\nUser-agent: PursePriceBot\nAllow: /\n")
        self.assertTrue(r.allowed("/collections/sale"))
        r = robots.Robots("User-agent: *\nAllow: /\n\nUser-agent: PursePriceBot\nDisallow: /\n")
        self.assertFalse(r.allowed("/collections/sale"))

    def test_longest_match_and_end_anchor(self):
        r = robots.Robots("User-agent: *\nDisallow: /shop\nAllow: /shop/sale\nDisallow: /*.pdf$\n")
        self.assertTrue(r.allowed("/shop/sale/bags"))
        self.assertFalse(r.allowed("/shop/new"))
        self.assertFalse(r.allowed("/files/a.pdf"))
        self.assertTrue(r.allowed("/files/a.pdf?x=1"))

    def test_empty_disallow_allows_everything(self):
        self.assertTrue(robots.Robots("User-agent: *\nDisallow:\n").allowed("/anything"))

    def test_user_agent_is_honest(self):
        self.assertTrue(robots.USER_AGENT.startswith("PursePriceBot/"))
        self.assertIn("purseprice.com/bot.html", robots.USER_AGENT)


def resp(status, body="", headers=None):
    return probe.Response("u", status, headers or {}, body)


class ProtectionTest(unittest.TestCase):
    def test_akamai(self):
        page = "<HTML><HEAD><TITLE>Access Denied</TITLE></HEAD> errors.edgesuite.net"
        self.assertEqual(resp(403, page, {"Server": "AkamaiGHost"}).protection, "Akamai")

    def test_cloudflare_challenge(self):
        self.assertEqual(resp(403, "<title>Just a moment...</title>").protection, "Cloudflare challenge")

    def test_plain_404_is_not_protection(self):
        self.assertEqual(resp(404, "Not found").protection, "")

    def test_unknown_403(self):
        self.assertEqual(resp(403, "Forbidden").protection, "HTTP 403")


class JsonLdTest(unittest.TestCase):
    def test_counts_products_with_prices(self):
        data = {"@context": "https://schema.org", "@graph": [
            {"@type": "Product", "name": "Bag", "offers": {"@type": "Offer", "price": "198.00"}},
            {"@type": "Product", "name": "No price"},
            {"@type": "BreadcrumbList"},
        ]}
        page = f'<script type="application/ld+json">{json.dumps(data)}</script>'
        self.assertEqual(probe.jsonld_products(page), (2, 1))


class ProbeTest(unittest.TestCase):
    def test_ai_rules_alone_do_not_exclude_a_shopify_store(self):
        pages = {
            "https://shop.example/robots.txt": resp(200, SHOPIFY_LIKE),
            "https://shop.example/": resp(200, "<link href='//cdn.shopify.com/x.css'>"),
            "https://shop.example/products.json?limit=1": resp(200, '{"products": []}'),
            "https://shop.example/collections.json?limit=250": resp(200, json.dumps({"collections": [
                {"handle": "sale", "products_count": 120}, {"handle": "new-arrivals", "products_count": 40}]})),
            "https://shop.example/collections/sale": resp(200, ""),
            "https://shop.example/sitemap.xml": resp(404),
        }
        out = probe.probe({"name": "Shop", "domain": "shop.example", "pages": ["/collections/sale"]}, get=lambda u: pages.get(u, resp(404)))
        self.assertEqual(out["verdict"], "candidate")
        self.assertEqual(out["sale_collections"], [["sale", 120]])
        self.assertIn("AI crawlers", out["reason"])
        self.assertEqual(out["ai_crawler_rules"]["ClaudeBot"], "blocks everything")

    def test_bot_protection_excludes(self):
        wall = resp(403, "<TITLE>Access Denied</TITLE>", {"Server": "AkamaiGHost"})
        out = probe.probe({"name": "Wall", "domain": "wall.example", "pages": ["/sale"]}, get=lambda u: wall)
        self.assertEqual(out["verdict"], "excluded")
        self.assertIn("Akamai", out["reason"])

    def test_robots_disallowed_paths_are_not_requested(self):
        requested = []

        def get(url):
            requested.append(url)
            return resp(200, "User-agent: *\nDisallow: /\n") if url.endswith("robots.txt") else resp(200)

        out = probe.probe({"name": "Closed", "domain": "closed.example", "pages": ["/sale"]}, get=get)
        self.assertEqual(requested, ["https://closed.example/robots.txt"])
        self.assertEqual(out["verdict"], "excluded")
        self.assertIn("all crawlers", out["reason"])


if __name__ == "__main__":
    unittest.main()

"""Retailer discovery: what each store allows and offers, as PursePriceBot sees it.

For every retailer in ``discovery/retailers.json`` it records:

* robots.txt: the rules that apply to PursePriceBot (the ``*`` group unless
  a group names us), kept apart from rules aimed only at AI crawlers, which
  don't decide anything for a price monitor (owner, 2026-11-30);
* active bot protection (Akamai "Access Denied", Cloudflare challenges,
  PerimeterX, DataDome, Incapsula) on any response;
* a public Shopify feed (``/products.json``, ``/collections.json``), with
  sale-like collections and their product counts;
* XML sitemaps and how many product URLs one product sitemap lists;
* JSON-LD Product data with prices on the listed pages and one product page.

It only requests URLs robots.txt allows for PursePriceBot, pauses between
requests, and never retries around a refusal. Results go to
``discovery/inventory.json`` and ``docs/retailer-inventory.md``.

    python -m discovery.probe              # every retailer
    python -m discovery.probe "Tory Burch" # one, printed, nothing written
"""

import gzip
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import robots
from stores.registry import STORES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "discovery", "retailers.json")
INVENTORY = os.path.join(ROOT, "discovery", "inventory.json")
REPORT = os.path.join(ROOT, "docs", "retailer-inventory.md")
DELAY = 2.0
TIMEOUT = 25
MAX_BYTES = 6_000_000
WHERE = "GitHub Actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "a local run"
SALE_WORDS = re.compile(r"sale|clearance|outlet|deal|markdown|last-chance|final|offer|promo", re.I)

PROTECTION_MARKERS = (
    ("Akamai", re.compile(r"<title>\s*access denied\s*</title>|errors\.edgesuite\.net|akamaighost", re.I)),
    ("Cloudflare challenge", re.compile(r"just a moment\.\.\.|cf-chl-|challenges\.cloudflare\.com|cf-mitigated", re.I)),
    ("PerimeterX", re.compile(r"px-captcha|perimeterx|_pxhd|press & hold", re.I)),
    ("DataDome", re.compile(r"datadome|captcha-delivery\.com", re.I)),
    ("Incapsula", re.compile(r"_incapsula_resource|incapsula incident", re.I)),
    ("Kasada", re.compile(r"kpsdk|x-kpsdk", re.I)),
)


class Response:
    def __init__(self, url, status, headers, body, error=""):
        self.url, self.status, self.headers, self.body, self.error = url, status, headers, body, error

    @property
    def protection(self):
        if self.status not in (401, 403, 405, 429, 503) and "captcha" not in self.body[:5000].lower():
            return ""
        haystack = self.body[:20000] + " " + " ".join(f"{k}: {v}" for k, v in self.headers.items())
        for name, pattern in PROTECTION_MARKERS:
            if pattern.search(haystack):
                return name
        return f"HTTP {self.status}" if self.status in (403, 429, 503) else ""


def fetch(url, sleep=time.sleep):
    sleep(DELAY)
    req = urllib.request.Request(url, headers={"User-Agent": robots.USER_AGENT, "Accept": "*/*", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read(MAX_BYTES)
            status, headers = resp.status, dict(resp.headers)
    except urllib.error.HTTPError as err:
        raw, status, headers = err.read(200_000), err.code, dict(err.headers or {})
    except Exception as err:  # DNS, TLS, timeout
        return Response(url, 0, {}, "", f"{type(err).__name__}: {err}"[:200])
    if headers.get("Content-Encoding") == "gzip" or url.endswith(".gz"):
        try:
            raw = gzip.decompress(raw)
        except OSError:
            pass
    return Response(url, status, headers, raw.decode("utf-8", "replace"))


def jsonld_products(page_html):
    """(products, products with a price) in a page's JSON-LD."""
    found = priced = 0
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page_html, re.S | re.I):
        try:
            data = json.loads(html.unescape(block.strip()))
        except ValueError:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                kind = node.get("@type")
                kinds = kind if isinstance(kind, list) else [kind]
                if "Product" in kinds or "ProductGroup" in kinds:
                    found += 1
                    if re.search(r'"(price|lowPrice)"\s*:\s*"?\d', json.dumps(node.get("offers", node.get("hasVariant", "")))):
                        priced += 1
                stack.extend(v for v in node.values() if isinstance(v, (list, dict)))
    return found, priced


def _locs(xml):
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)


def probe(retailer, get=fetch, active=()):
    domain = retailer["domain"]
    base = f"https://{domain}"
    out = {"name": retailer["name"], "domain": domain, "scraping": retailer["name"] in active,
           "terms": retailer.get("terms", "not reviewed"), "affiliate": retailer.get("affiliate", "not checked"),
           "checked": [], "protection": "", "platform": ""}

    def get_allowed(path, kind):
        url = path if path.startswith("http") else base + path
        if not rules.allowed(robots.path_of(url)):
            out["checked"].append({"kind": kind, "url": url, "result": "not requested: robots.txt disallows it for PursePriceBot"})
            out.setdefault("robots_blocks", []).append(robots.path_of(url))
            return None
        resp = get(url)
        prot = resp.protection
        if prot and not out["protection"]:
            out["protection"] = prot
        note = resp.error or (f"bot protection ({prot})" if prot else "")
        out["checked"].append({"kind": kind, "url": url, "status": resp.status, **({"note": note} if note else {})})
        return resp

    r = get(base + "/robots.txt")
    out["robots_status"] = r.status or r.error
    if r.protection:
        out["protection"] = r.protection
    rules = robots.Robots(r.body if r.status == 200 else "")
    out["ai_crawler_rules"] = rules.ai_rules()
    out["sitemaps_listed"] = rules.sitemaps[:10]

    home = get_allowed("/", "home page")
    if home is not None and re.search(r"cdn\.shopify\.com|Shopify\.theme|shopify-section", home.body[:300000]):
        out["platform"] = "Shopify"

    # Shopify feeds
    feed = get_allowed("/products.json?limit=1", "Shopify products feed")
    if feed is not None and feed.status == 200 and feed.body.lstrip().startswith("{"):
        out["platform"] = "Shopify"
        out["shopify_feed"] = True
        cols = get_allowed("/collections.json?limit=250", "Shopify collections")
        if cols is not None and cols.status == 200:
            try:
                data = json.loads(cols.body).get("collections", [])
                out["sale_collections"] = sorted(
                    ([c["handle"], c.get("products_count", 0)] for c in data if SALE_WORDS.search(c["handle"])),
                    key=lambda c: -c[1])[:8]
            except ValueError:
                pass
    else:
        out["shopify_feed"] = False

    # Sale / listing pages: JSON-LD prices
    for path in retailer.get("pages", []):
        resp = get_allowed(path, "listing page")
        if resp is not None and resp.status == 200:
            n, priced = jsonld_products(resp.body)
            out["checked"][-1]["jsonld_products"] = n
            out["checked"][-1]["jsonld_priced"] = priced

    # Sitemaps: one product sitemap's size, and one product page's JSON-LD
    sitemap = (rules.sitemaps or [base + "/sitemap.xml"])[0]
    sm = get_allowed(sitemap, "sitemap")
    if sm is not None and sm.status == 200 and "<loc>" in sm.body:
        locs = _locs(sm.body)
        children = [u for u in locs if re.search(r"\.xml(\.gz)?($|\?)", u)]
        product_maps = [u for u in children if re.search(r"product", u, re.I)] or children
        out["sitemap_children"] = len(children)
        product_urls = [u for u in locs if not re.search(r"\.xml", u)]
        if product_maps:
            child = get_allowed(product_maps[0], "product sitemap")
            if child is not None and child.status == 200:
                product_urls = [u for u in _locs(child.body) if not re.search(r"\.xml", u)]
        out["sitemap_product_urls"] = len(product_urls)
        sample = next((u for u in product_urls if re.search(r"/products?/|/p/|\.html|/product/", u)), None)
        if sample:
            page = get_allowed(sample, "product page")
            if page is not None and page.status == 200:
                n, priced = jsonld_products(page.body)
                out["checked"][-1]["jsonld_products"] = n
                out["checked"][-1]["jsonld_priced"] = priced

    out["verdict"], out["reason"] = verdict(out)
    return out


def verdict(r):
    priced_pages = [c for c in r["checked"] if c.get("jsonld_priced")]
    ai_note = " robots.txt also has rules for AI crawlers, which don't apply to PursePriceBot." if r["ai_crawler_rules"] else ""
    if r["scraping"]:
        return "scraping", "Listed on the site." + ai_note
    if r.get("shopify_feed"):
        cols = ", ".join(f"{h} ({n})" for h, n in r.get("sale_collections", [])[:3]) or "no sale-named collection; the whole catalog would be read"
        return "candidate", f"Public Shopify feed allowed for PursePriceBot. Sale collections: {cols}." + ai_note
    if priced_pages:
        return "candidate", "Pages allowed for PursePriceBot carry JSON-LD prices; needs its own page scraper." + ai_note
    if r["protection"]:
        return "excluded", f"Active bot protection ({r['protection']}) refuses automated requests from {WHERE}; not worked around. An affiliate or partner feed may be the route." + ai_note
    if r.get("robots_blocks"):
        return "excluded", "robots.txt disallows the needed paths for all crawlers: " + ", ".join(r["robots_blocks"][:3]) + "." + ai_note
    return "needs review", "Reachable, but no feed or JSON-LD prices found on the pages tried; needs a look by hand." + ai_note


def report(results, when):
    lines = [
        "# Retailer inventory",
        "",
        f"Generated by `python -m discovery.probe` on {when} (UTC) from {WHERE} as PursePriceBot (`{robots.USER_AGENT}`).",
        "Rules aimed only at AI crawlers are listed but don't exclude a store; active bot protection and robots.txt rules for all crawlers do.",
        "Terms of service and affiliate programs are notes for the owner to verify.",
        "",
        "| Retailer | Verdict | Platform | Shopify feed | Sitemap product URLs | JSON-LD prices | Bot protection | AI-crawler rules |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        priced = sum(c.get("jsonld_priced", 0) for c in r["checked"])
        ai = ", ".join(f"{k}: {v}" for k, v in list(r["ai_crawler_rules"].items())[:3]) or "none"
        lines.append(f"| {r['name']} | **{r['verdict']}** | {r['platform'] or '?'} | {'yes' if r.get('shopify_feed') else 'no'} | "
                     f"{r.get('sitemap_product_urls', '-')} | {priced or 'none'} | {r['protection'] or 'none seen'} | {ai} |")
    lines += ["", "## Details", ""]
    for r in results:
        ai = ", ".join(f"{k} ({v})" for k, v in r["ai_crawler_rules"].items()) or "none"
        lines += [f"### {r['name']} ({r['domain']})", "", f"- **{r['verdict']}**: {r['reason']}",
                  f"- AI-crawler rules (recorded only): {ai}",
                  f"- robots.txt: HTTP {r['robots_status']}; sitemaps listed: {len(r['sitemaps_listed'])}",
                  f"- Terms: {r['terms']}. Affiliate: {r['affiliate']}."]
        if r.get("sale_collections"):
            lines.append("- Sale collections: " + ", ".join(f"`{h}` ({n})" for h, n in r["sale_collections"]))
        for c in r["checked"]:
            bits = [str(c.get("status", "")), c.get("result", ""), c.get("note", "")]
            if "jsonld_products" in c:
                bits.append(f"JSON-LD products {c['jsonld_products']}, priced {c['jsonld_priced']}")
            lines.append(f"  - {c['kind']}: `{c['url']}` → " + "; ".join(b for b in bits if b))
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(CONFIG) as fh:
        retailers = json.load(fh)["retailers"]
    active = {s.name for s in STORES}
    if argv:
        for r in retailers:
            if r["name"].lower() == argv[0].lower():
                print(json.dumps(probe(r, active=active), indent=1))
        return 0
    results = []
    for r in retailers:
        try:
            results.append(probe(r, active=active))
        except Exception as err:  # one retailer must not stop the inventory
            results.append({"name": r["name"], "domain": r["domain"], "verdict": "needs review", "reason": f"probe error: {err}",
                            "checked": [], "ai_crawler_rules": {}, "protection": "", "platform": "", "robots_status": "?",
                            "sitemaps_listed": [], "terms": r.get("terms", ""), "affiliate": r.get("affiliate", ""), "scraping": False})
        print(f"{r['name']}: {results[-1]['verdict']}: {results[-1]['reason']}", flush=True)
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    with open(INVENTORY, "w") as fh:
        json.dump({"generated_at": when, "probed_from": WHERE, "user_agent": robots.USER_AGENT, "retailers": results}, fh, indent=1)
        fh.write("\n")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w") as fh:
        fh.write(report(results, when) + "\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(report(results, when) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

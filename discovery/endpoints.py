"""Feasibility probe for specific store endpoints, as PursePriceBot.

For each endpoint in ``discovery/endpoints.json``, in this order:

1. **Terms.** Read the site's terms of use (the first "terms" link on its
   home page) and quote any clause about robots, spiders, scraping or
   automated access. When a clause prohibits automated access, or the
   terms can't be read, the endpoint is **not requested**: the owner
   decides from the quoted clause.
2. **robots.txt.** The rules for PursePriceBot (else ``*``); a disallowed
   endpoint is not requested.
3. **One request** to the endpoint, measuring: status, size, bot
   protection, product count, JSON-LD, embedded product JSON, regular and
   sale prices, color and SKU fields, pagination that robots.txt allows,
   and a recommended approach.

Nothing is retried around a refusal, and no production scraper is built.

    python -m discovery.endpoints   # writes docs/endpoint-feasibility.md
"""

import json
import os
import re
import sys
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import robots
from discovery.probe import fetch, jsonld_products

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "discovery", "endpoints.json")
REPORT = os.path.join(ROOT, "docs", "endpoint-feasibility.md")
WHERE = "GitHub Actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "a local run"

AUTOMATION = re.compile(r"robot|spider|scrap|crawl|data[- ]mining|automated (?:means|system|software|tool|process)|automatic (?:device|means)|\bbots?\b|harvest", re.I)
PROHIBITION = re.compile(
    r"(?:you|user|users)\s+(?:agree\s+)?(?:will\s+|shall\s+|may\s+|must\s+)?not\b|agree not to|\bprohibit\w*|not (?:permitted|allowed|authorized)"
    r"|without (?:our |the )?(?:prior |express |written |explicit )+(?:written )?(?:consent|permission|authori[sz]ation)|you may not|is forbidden"
    r"|(?:license|right|permission)s? (?:does|do|shall) not (?:include|extend|permit)|does not include|not to (?:use|access)|no (?:robot|spider|scraper)",
    re.I,
)
TERMS_PATHS = ("/terms-of-use", "/terms", "/terms-and-conditions", "/legal/terms-of-use", "/legal", "/conditions-of-use",
               "/help/terms-of-use", "/customer-service/terms-of-use", "/info/terms-of-use.html", "/terms-of-use.html")
REGULAR_KEYS = r"listPrice|originalPrice|regularPrice|wasPrice|compareAtPrice|compare_at_price|strikeThroughPrice|strikethroughPrice|fullPrice|retailPrice|msrp|standardPrice|basePrice|maxPrice"
SALE_KEYS = r"salePrice|finalPrice|currentPrice|promoPrice|sellingPrice|offerPrice|clearancePrice|minPrice|price"
REGULAR_HTML = r"strike-through|strikethrough|line-through|was-price|price--original|original-price|price-original|compare-at|<del[ >]|<s[ >]|list-price|regular-price"
COLOR_KEYS = r"colorName|colorDescription|color|colour|swatch"
SKU_KEYS = r"sku|skuId|upc|variantId|styleNumber|productId|data-pid|data-sku"
PAGE_PARAMS = ("page", "p", "start", "sz", "offset", "No", "pageNum", "pg", "Nrpp", "cursor")
EMBED_PATTERNS = (
    ("__NEXT_DATA__", r'<script id="__NEXT_DATA__"'),
    ("Next.js flight data", r"self\.__next_f\.push"),
    ("window state", r"window\.__(?:INITIAL_STATE|PRELOADED_STATE|APOLLO_STATE|STATE|NUXT|INITIAL_DATA)__"),
    ("JSON script tag", r'<script[^>]+type="application/json"'),
    ("utag/data layer products", r"utag_data|dataLayer.*product_id"),
)


def sentences(text):
    text = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S | re.I))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.split(r"(?<=[.!?])\s+(?=[A-Z(“\"])", text)


def _terms_links(home_html, base):
    """Candidate terms-of-use URLs, best first."""
    scored = []
    for href, label in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', home_html, re.S | re.I):
        text = f"{href} {re.sub(r'<[^>]+>', ' ', label)}".lower()
        if re.search(r"ship|sale|offer|promo|gift|reward|financ|credit|card|loyal|text|sms|return|privacy|accessib", text):
            continue
        if re.search(r"terms[ _-]*(?:of[ _-]*)?(?:use|service)|terms[ _&-]*(?:and|&|amp;)[ _-]*conditions|conditions[ _-]*of[ _-]*use", text):
            scored.append((0, href))
        elif re.search(r"\bterms\b|legal", text):
            scored.append((1, href))
    urls = [urljoin(base, h.replace("&amp;", "&")) for _, h in sorted(scored)]
    return list(dict.fromkeys(urls + [base + p for p in TERMS_PATHS]))


def check_terms(home_html, base, rules, get, max_tries=4):
    """(status, terms_url, clauses). status: prohibits | silent | unreadable.

    "silent" only when a real terms page was read (it says "terms" and has
    some length) and no clause prohibits automated access.
    """
    tried = 0
    for url in _terms_links(home_html, base):
        if tried >= max_tries:
            break
        if not rules.allowed(robots.path_of(url)):
            continue
        tried += 1
        resp = get(url)
        if resp.protection or resp.status != 200:
            continue
        parts = sentences(resp.body)
        text = " ".join(parts)
        if len(text) < 4000 or not re.search(r"terms (?:of use|and conditions|of service)|conditions of use", text, re.I):
            continue
        clauses = []
        for i, sentence in enumerate(parts):
            if AUTOMATION.search(sentence):
                window = " ".join(parts[max(0, i - 1): i + 1])
                clauses.append((bool(PROHIBITION.search(window)), window.strip()[:500]))
        prohibiting = [c for bad, c in clauses if bad]
        return ("prohibits" if prohibiting else "silent"), url, (prohibiting or [c for _, c in clauses])[:3]
    return "unreadable", "", [f"no readable terms-of-use page found ({tried} tried; it may load by script)"]


def count_products(page, ld_products):
    counts = {"JSON-LD products": ld_products}
    items = re.findall(r'"@type"\s*:\s*"ListItem"', page)
    if items:
        counts["JSON-LD list items"] = len(items)
    pids = set(re.findall(r'data-(?:pid|product-id|productid|sku|style)="([^"]+)"', page))
    if pids:
        counts["product tiles (data ids)"] = len(pids)
    totals = []
    for pattern in (r'"(?:total|totalCount|totalResults|totalProducts|productCount|resultsCount|numFound|searchNbResult|hits)"\s*:\s*(\d+)',
                    r">\s*([\d,]+)\s*(?:Items|Results|Products|Styles|items|results|products|styles)\b"):
        totals += [int(n.replace(",", "")) for n in re.findall(pattern, page)]
    totals = [n for n in totals if 0 < n < 100000]
    if totals:
        counts["reported total"] = max(set(totals), key=totals.count)
    return counts


def pagination(page, url, rules):
    found = {}
    path = urlsplit(url).path
    for href in re.findall(r'href="([^"]+)"', page):
        h = urlsplit(urljoin(url, href.replace("&amp;", "&")))
        if h.path.rstrip("/") != path.rstrip("/"):
            continue
        for k, v in parse_qsl(h.query):
            if k in PAGE_PARAMS and k not in found:
                found[k] = urlunsplit(h)
    for k in re.findall(r'[?&](' + "|".join(PAGE_PARAMS) + r')=\d+', page):
        found.setdefault(k, None)
    result = {}
    for k, example in found.items():
        example = example or urlunsplit(urlsplit(url)._replace(query=urlencode(parse_qsl(urlsplit(url).query) + [(k, "2")])))
        result[k] = "allowed" if rules.allowed(robots.path_of(example)) else "disallowed by robots.txt"
    return result


def analyse(page):
    ld_n, ld_priced = jsonld_products(page)
    ld_blocks = re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I)
    ld_regular = any(re.search(r'"(?:highPrice|priceSpecification|StrikethroughPrice|ListPrice)"', b) for b in ld_blocks)
    embedded = [name for name, pat in EMBED_PATTERNS if re.search(pat, page)]
    regular_keys = sorted(set(re.findall(r'"(' + REGULAR_KEYS + r')"\s*:', page)))
    sale_keys = sorted(set(re.findall(r'"(' + SALE_KEYS + r')"\s*:', page)))
    regular_html = bool(re.search(REGULAR_HTML, page, re.I))
    colors = sorted(set(re.findall(r'"(' + COLOR_KEYS + r')"\s*:', page)) | ({"swatch markup"} if re.search(r"swatch", page, re.I) else set()))
    skus = sorted(set(re.findall(r'"(' + SKU_KEYS + r')"\s*:', page)) | set(re.findall(r"(data-pid|data-sku)=", page)))
    return {
        "jsonld": {"blocks": len(ld_blocks), "products": ld_n, "priced": ld_priced, "regular price": ld_regular},
        "embedded": embedded,
        "regular price": regular_keys[:6] + (["struck-through price in HTML"] if regular_html else []),
        "sale price": sale_keys[:6],
        "color": colors[:5],
        "sku": skus[:6],
    }


def recommend(r):
    if r.get("skipped"):
        return r["skipped"]
    if r["protection"]:
        return f"Excluded: bot protection ({r['protection']}). Not worked around; an affiliate or partner product feed is the route."
    if r["status"] != 200:
        return f"Recheck the URL: HTTP {r['status']}."
    a = r["analysis"]
    has_regular = bool(a["regular price"]) or a["jsonld"]["regular price"]
    pages = [k for k, v in r["pagination"].items() if v == "allowed"]
    paging = f"; paginate with `{pages[0]}`" if pages else "; no allowed pagination seen (first page only, or narrow by category)"
    if a["embedded"] and a["regular price"] and [k for k in a["regular price"] if "HTML" not in k]:
        return f"Embedded JSON parser ({a['embedded'][0]}): regular and sale prices in data" + paging + "."
    if a["jsonld"]["priced"] and a["jsonld"]["regular price"]:
        return "JSON-LD parser: sale and regular prices in structured data" + paging + "."
    if has_regular and (a["sku"] or a["jsonld"]["products"]):
        return "HTML tile parser: struck-through regular price in markup" + paging + "."
    if a["jsonld"]["priced"]:
        return "JSON-LD gives sale prices only; the regular price needs the HTML or product pages" + paging + "."
    return "Needs a look by hand: no product data recognised on the page (it may load products by script)."


def probe_endpoint(entry, get=fetch, terms_cache=None):
    terms_cache = {} if terms_cache is None else terms_cache
    url = entry["url"]
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    r = {"store": entry["store"], "url": url, "status": None, "size": 0, "protection": "", "pagination": {}}

    rb = get(base + "/robots.txt")
    rules = robots.Robots(rb.body if rb.status == 200 else "")
    r["robots_status"] = rb.status or rb.error
    r["ai_crawler_rules"] = rules.ai_rules()
    if rb.protection:
        r["protection"] = rb.protection

    if base not in terms_cache:
        home = get(base + "/") if rules.allowed("/") else None
        if home is None:
            terms_cache[base] = ("unreadable", "", ["robots.txt disallows the home page"], "")
        elif home.protection or home.status != 200:
            terms_cache[base] = ("unreadable", "", [f"home page returned {home.status}"], home.protection)
        else:
            terms_cache[base] = check_terms(home.body, base, rules, get) + ("",)
    terms_status, terms_url, clauses, home_protection = terms_cache[base]
    r.update(terms=terms_status, terms_url=terms_url, terms_clauses=clauses)
    if home_protection and not r["protection"]:
        r["protection"] = home_protection

    if not rules.allowed(robots.path_of(url)):
        r["skipped"] = "Not requested: robots.txt disallows this URL for all crawlers / PursePriceBot."
    elif terms_status == "prohibits":
        r["skipped"] = "Not requested: the site's terms prohibit automated access (clause quoted). Needs the owner's review, permission, or an affiliate feed."
    elif terms_status == "unreadable":
        why = clauses[0] if clauses else "unknown"
        r["skipped"] = f"Not requested: terms couldn't be checked ({why}{', ' + r['protection'] if r['protection'] else ''})."
    else:
        resp = get(url)
        r.update(status=resp.status or resp.error, size=len(resp.body), final_url=resp.url)
        if resp.protection:
            r["protection"] = resp.protection
        if resp.status == 200 and not resp.protection:
            r["analysis"] = analyse(resp.body)
            r["products"] = count_products(resp.body, r["analysis"]["jsonld"]["products"])
            r["pagination"] = pagination(resp.body, url, rules)
    r["recommendation"] = recommend(r)
    return r


def _cell(v):
    if v in (None, "", [], {}):
        return "–"
    if isinstance(v, dict):
        return ", ".join(f"{k}: {x}" for k, x in v.items())
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v).replace("|", "/")


def report(results, when):
    lines = [
        "# Endpoint feasibility",
        "",
        f"Probed {when} (UTC) from {WHERE} as `{robots.USER_AGENT}`: terms first, then robots.txt, then at most one request per endpoint. Bot protection is recorded, never worked around.",
        "",
        "| Store | HTTP | Size | Bot protection | Terms | Products | JSON-LD | Embedded JSON | Regular price | Sale price | Color / SKU | Pagination (robots) | Recommended approach |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        a = r.get("analysis") or {}
        ld = a.get("jsonld") or {}
        size = f"{r['size'] // 1024} KB" if r.get("size") else "–"
        lines.append("| " + " | ".join([
            r["store"], _cell(r.get("status") if not r.get("skipped") else "not requested"), size,
            _cell(r["protection"]) if r["protection"] else "none seen", r["terms"],
            _cell(r.get("products")),
            (f"{ld.get('products', 0)} products, {ld.get('priced', 0)} priced" + (", regular price" if ld.get("regular price") else "")) if a else "–",
            _cell(a.get("embedded")), _cell(a.get("regular price")), _cell(a.get("sale price")),
            _cell((a.get("color") or []) + (a.get("sku") or [])), _cell(r.get("pagination")), r["recommendation"],
        ]) + " |")
    lines += ["", "## Terms clauses", ""]
    seen = set()
    for r in results:
        key = r["terms_url"] or r["store"]
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"- **{r['store'].split(' (')[0]}** ({r['terms']}): {r['terms_url'] or 'no terms page read'}")
        for c in r["terms_clauses"]:
            lines.append(f"  - “{c}”")
    lines += ["", "## AI-crawler rules (recorded only; they don't apply to PursePriceBot)", ""]
    for r in results:
        if r["ai_crawler_rules"]:
            lines.append(f"- {r['store']}: " + ", ".join(f"{k} ({v})" for k, v in list(r["ai_crawler_rules"].items())[:6]))
    return "\n".join(lines) + "\n"


def main():
    from datetime import datetime, timezone

    with open(CONFIG) as fh:
        entries = json.load(fh)["endpoints"]
    cache, results = {}, []
    for e in entries:
        try:
            results.append(probe_endpoint(e, terms_cache=cache))
        except Exception as err:  # one endpoint must not stop the matrix
            results.append({"store": e["store"], "url": e["url"], "status": None, "size": 0, "protection": "", "terms": "?",
                            "terms_url": "", "terms_clauses": [], "ai_crawler_rules": {}, "pagination": {},
                            "recommendation": f"Probe error: {type(err).__name__}: {err}"[:200]})
        print(f"{results[-1]['store']}: {results[-1]['recommendation']}", flush=True)
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    text = report(results, when)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w") as fh:
        fh.write(text)
    with open(os.path.join(ROOT, "discovery", "endpoints-result.json"), "w") as fh:
        json.dump(results, fh, indent=1)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as fh:
            fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

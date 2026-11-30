"""One-off: how Michael Kors' sale pages are built, as PursePriceBot sees them."""
import json, re, sys, time, urllib.request, urllib.error
sys.path.insert(0, ".")
import robots

BASE = "https://www.michaelkors.com"

def get(url):
    time.sleep(2.5)
    req = urllib.request.Request(url, headers={"User-Agent": robots.USER_AGENT, "Accept": "text/html,application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(3000).decode("utf-8", "replace"), dict(e.headers or {})

st, rb, _ = get(BASE + "/robots.txt")
rules = robots.Robots(rb)
print("robots", st)
print("\n".join(l for l in rb.splitlines() if l.lower().startswith(("user-agent", "disallow", "allow", "crawl")))[:3000])

st, home, hd = get(BASE + "/")
print("home", st, len(home), {k: v for k, v in hd.items() if k.lower() in ("server", "x-powered-by", "content-type")})
links = sorted(set(re.findall(r'href="([^"]*sale[^"]*)"', home, re.I)))
print("sale links:", links[:60])

cands = [l for l in links if re.search(r"handbag|bag", l, re.I)] + [l for l in links if l.rstrip("/").endswith("sale")] + ["/sale/", "/women/sale/handbags/", "/sale/view-all-sale/"]
seen = set()
for path in cands:
    url = path if path.startswith("http") else BASE + path
    if url in seen or "michaelkors.com" not in url: continue
    seen.add(url)
    if len(seen) > 5: break
    if not rules.allowed(robots.path_of(url)):
        print("DISALLOWED", url); continue
    st, page, hd = get(url)
    print("\n=====", st, url, len(page))
    ld = re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S)
    print("ld blocks", len(ld), [b[:300] for b in ld[:2]])
    print("next_data", "__NEXT_DATA__" in page, "next_f", page.count("self.__next_f.push"), "state vars", re.findall(r"window\.(__[A-Z_]+__)", page)[:5])
    print("data-pid", page.count('data-pid="'), "| counts", re.findall(r"(\d+)\s*(?:results|items|products|Results|Items|Products)", page)[:5])
    print("page params", sorted(set(re.findall(r'[?&](start|sz|page|offset|No|Nrpp)=', page)))[:10])
    i = page.find("strike") if "strike" in page else page.find("price")
    print("price snippet:", re.sub(r"\s+", " ", page[max(0, i - 800): i + 700]))
    m = re.search(r'"(?:listPrice|originalPrice|wasPrice|strikeThroughPrice|regularPrice|salePrice)"\s*:\s*[^,}]{1,40}', page)
    print("price keys:", m.group(0) if m else None, sorted(set(re.findall(r'"(\w*[Pp]rice\w*)"\s*:', page)))[:30])

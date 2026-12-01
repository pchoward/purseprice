"""The static site: one ``index.html`` with the offers, styles and script inline.

The filters stay fully visible (as on ShredDeals, they're the point of the
site). Filter state lives in the URL, so a filtered view can be shared:
``?store=``, ``?type=``, ``?mat=``, ``?min=``, ``?max=``, ``?off=``,
``?q=``, ``?sort=``, ``?teams=hide``, ``?stock=1``, ``?only=new|drop|lowest``.
Never rename these; old links must keep working.
"""

import html
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from categories import CATEGORIES

ROOT = os.path.dirname(os.path.abspath(__file__))
HISTORY_POINTS_ON_PAGE = 60

_FIELDS = ("key", "store", "brand", "title", "url", "image", "category", "material", "collection",
           "price", "was", "pct_off", "colors", "in_stock", "new", "drop", "prev", "lowest", "first_seen", "stale")


def _slim(row):
    out = {k: row[k] for k in _FIELDS if row.get(k) not in (None, False, "", [])}
    if row.get("history"):
        out["h"] = [p for _, p in row["history"][-HISTORY_POINTS_ON_PAGE:]]
    return out


def _embed(data):
    """JSON safe inside a <script> element."""
    return json.dumps(data, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")


def render(result, run_health):
    offers = [_slim(r) for r in result["offers"]]
    when = datetime.fromisoformat(result["generated_at"]).astimezone(ZoneInfo("America/New_York"))
    updated = when.strftime("%b %-d, %Y at %-I:%M %p ET")
    failed = [name for name, h in run_health.items() if not h.get("ok")]
    stores = sorted({o["store"] for o in offers})
    payload = {"offers": offers, "categories": list(CATEGORIES), "updated": updated, "failed": failed, "stores": stores}
    with open(os.path.join(ROOT, "site.css")) as fh:
        css = fh.read()
    with open(os.path.join(ROOT, "site.js")) as fh:
        js = fh.read()
    note = ""
    if failed:
        note = f'<p class="notice" role="status">Couldn\'t refresh {html.escape(", ".join(failed))} today; showing its last prices.</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PursePrice: designer handbags on sale</title>
<meta name="description" content="Marked-down handbags from Dooney &amp; Bourke and more, checked every day. Filter by bag type, price and discount.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='5' y='11' width='22' height='17' rx='4' fill='%237a2e4d'/%3E%3Cpath d='M11 11a5 5 0 0 1 10 0' fill='none' stroke='%237a2e4d' stroke-width='2.5'/%3E%3C/svg%3E">
<style>{css}</style>
</head>
<body>
<header class="masthead">
  <div class="wrap">
    <a class="brand" href="./">Purse<span>Price</span></a>
    <p class="tagline">Designer handbags on sale, checked every day.</p>
    <p class="stats" id="stats">{len(offers)} bags on sale · updated {html.escape(updated)}</p>
  </div>
</header>
<main class="wrap layout">
  <aside class="filters" id="filters" aria-label="Filters"></aside>
  <section class="results" aria-label="Deals">
    {note}
    <div class="toolbar">
      <p id="count" aria-live="polite"></p>
      <div class="controls">
      <label class="sort">% off
        <select id="off"></select>
      </label>
      <label class="sort">Sort
        <select id="sort">
          <option value="off">Biggest % off</option>
          <option value="price">Lowest price</option>
          <option value="price-desc">Highest price</option>
          <option value="save">Most $ saved</option>
          <option value="new">Newest</option>
        </select>
      </label>
      </div>
    </div>
    <ul class="grid" id="grid"></ul>
    <button class="more" id="more" type="button" hidden>Show more</button>
  </section>
</main>
<footer class="wrap footer">
  <p>Prices come from each store's own listings and can change at any time; check the store before you buy.
  "Was" prices are the store's own regular price. PursePrice is independent and isn't owned or endorsed by any brand or store.
  We may earn a commission when you buy through our links, at no extra cost to you (<a href="disclosure.html">affiliate disclosure</a>).</p>
  <nav class="footer-nav"><a href="about.html">About</a><a href="privacy.html">Privacy</a><a href="disclosure.html">Affiliate disclosure</a><a href="bot.html">PursePriceBot</a></nav>
</footer>
<script id="data" type="application/json">{_embed(payload)}</script>
<script>{js}</script>
</body>
</html>
"""


def write(result, run_health, path):
    with open(path, "w") as fh:
        fh.write(render(result, run_health))

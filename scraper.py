"""Daily run: read every store, keep the marked-down bags, build the page.

Each store runs on its own; one that fails (blocked, timed out, changed
format) is reported in ``data/health.json`` and keeps yesterday's offers on
the page instead of emptying them.

    python scraper.py            # scrape, update data/, write index.html
    python scraper.py --no-page  # data only
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import history
import page
from filters import keep
from stores.registry import STORES

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OFFERS = os.path.join(DATA, "offers.json")
HISTORY = os.path.join(DATA, "price_history.json")
HEALTH = os.path.join(DATA, "health.json")
EASTERN = ZoneInfo("America/New_York")

logger = logging.getLogger("scraper")


def _read_json(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    with open(path, "w") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")


def _scrape(store):
    return store.scrape()


def run(stores=STORES, scrape=_scrape, now=None):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(EASTERN).date().isoformat()
    previous = {o["key"]: o for o in _read_json(OFFERS, {}).get("offers", [])}
    hist = history.load(HISTORY)
    health = _read_json(HEALTH, {"runs": []})

    kept, run_health = [], {}
    for store in stores:
        try:
            offers = scrape(store)
        except Exception as exc:  # one store must never sink the run
            logger.exception("%s failed", store.name)
            stale = [o for o in previous.values() if o["store"] == store.name]
            run_health[store.name] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:300], "kept_from_last_run": len(stale)}
            kept.extend(("stale", o) for o in stale)
            continue
        good = [o for o in offers if keep(o)]
        run_health[store.name] = {"ok": True, "marked_down": len(offers), "listed": len(good)}
        kept.extend(("fresh", o) for o in good)
        logger.info("%s: %d marked down, %d listed", store.name, len(offers), len(good))

    fresh = [o for kind, o in kept if kind == "fresh"]
    badges = history.update(hist, fresh, today)
    history.prune(hist, today)

    rows = []
    for kind, o in kept:
        if kind == "fresh":
            row = o.to_dict()
            row.update({k: v for k, v in badges[o.key].items() if k != "points"})
            row["history"] = badges[o.key]["points"]
        else:
            row = dict(o, stale=True)
        rows.append(row)
    rows.sort(key=lambda r: (-r["pct_off"], r["price"]))

    gone = sorted(set(previous) - {r["key"] for r in rows})
    result = {"generated_at": now.isoformat(timespec="seconds"), "date": today, "offers": rows, "gone_since_last_run": len(gone)}
    os.makedirs(DATA, exist_ok=True)
    _write_json(OFFERS, result)
    history.save(HISTORY, hist)
    health["runs"] = (health.get("runs", []) + [{"date": today, "at": result["generated_at"], "stores": run_health}])[-60:]
    _write_json(HEALTH, health)
    return result, run_health


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-page", action="store_true", help="update data only")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    result, run_health = run()
    if not args.no_page:
        page.write(result, run_health, os.path.join(ROOT, "index.html"))
    failed = [name for name, h in run_health.items() if not h["ok"]]
    print(f"{len(result['offers'])} offers; failed stores: {', '.join(failed) or 'none'}")
    # Fail the workflow only when every store failed.
    return 1 if failed and len(failed) == len(run_health) else 0


if __name__ == "__main__":
    sys.exit(main())

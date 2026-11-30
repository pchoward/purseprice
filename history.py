"""Daily price history per offer, and the badges it gives.

``data/price_history.json`` maps an offer key to its first-seen date and a
bounded list of ``[date, price]`` points (one per day, newest last). It
answers "is this new?", "did it drop since the last run?" and "is this the
lowest price we've seen?".
"""

import json
import os

MAX_POINTS = 180  # about six months of daily runs
PRUNE_AFTER_DAYS = 120  # forget offers not seen for this long


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path) as fh:
        return json.load(fh)


def save(path, history):
    with open(path, "w") as fh:
        json.dump(history, fh, indent=0, sort_keys=True, separators=(",", ":"))
        fh.write("\n")


def update(history, offers, today):
    """Record today's prices; return {key: badges} for the offers.

    Badges: ``new`` (first seen today), ``drop`` (cheaper than its previous
    recorded price, with ``prev`` set), ``lowest`` (at or below every price
    on record and seen before today).
    """
    badges = {}
    for offer in offers:
        entry = history.setdefault(offer.key, {"first_seen": today, "points": []})
        points = entry["points"]
        earlier = [p for d, p in points if d != today]
        info = {"new": entry["first_seen"] == today, "first_seen": entry["first_seen"]}
        if earlier:
            prev = earlier[-1]
            if offer.price < prev:
                info["drop"] = True
                info["prev"] = prev
            if offer.price <= min(earlier) and offer.price < max(earlier):
                info["lowest"] = True
        if points and points[-1][0] == today:
            points[-1][1] = offer.price
        else:
            points.append([today, offer.price])
        del points[:-MAX_POINTS]
        entry["last_seen"] = today
        info["points"] = list(points)
        badges[offer.key] = info
    return badges


def prune(history, today):
    """Drop offers not seen for PRUNE_AFTER_DAYS."""
    from datetime import date

    cutoff = date.fromisoformat(today).toordinal() - PRUNE_AFTER_DAYS
    for key in [k for k, v in history.items() if date.fromisoformat(v.get("last_seen", today)).toordinal() < cutoff]:
        del history[key]

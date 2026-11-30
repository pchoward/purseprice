"""Which marked-down offers the site lists.

Only bags marked down from the store's own regular price are listed, as on
ShredDeals. The thresholds are the owner's call; change them here.
"""

import re

from categories import is_bag

MIN_PERCENT_OFF = 10  # owner, 2026-11-30: the page offers a 10%+ step
MIN_DOLLARS_OFF = 2.0
MIN_PRICE = 10.0  # drops gift tags, swatches and similar


# New bags only (owner, 2026-11-30): ILoveDooney also sells pre-owned bags.
_NOT_NEW = re.compile(r"pre-?loved|pre-?owned|\bused\b|refurbished|second ?hand|\bas[- ]is\b", re.I)


def reject_reason(offer):
    if _NOT_NEW.search(offer.title):
        return "not new"
    if not is_bag(offer.title):
        return "not a bag"
    if offer.price < MIN_PRICE:
        return "price below minimum"
    if offer.dollars_off < MIN_DOLLARS_OFF:
        return "less than $2 off"
    if offer.pct_off < MIN_PERCENT_OFF:
        return f"less than {MIN_PERCENT_OFF}% off"
    if offer.category == "Accessory" and "gift card" in offer.title.lower():
        return "gift card"
    return ""


def keep(offer):
    return not reject_reason(offer)

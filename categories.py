"""Bag type, material and licensed line, read from a product's title and tags.

Stores file bags differently (Dooney's ``product_type`` is the model name,
e.g. "Domed Satchel"), so the title decides. Rules run in order and the
first match wins, which is why "Crossbody Pouchette" is a Crossbody and
"Continental Clutch" (a zip wallet) is a Wallet.
"""

import re

CATEGORIES = (
    "Crossbody",
    "Satchel",
    "Tote",
    "Shoulder & Hobo",
    "Backpack",
    "Travel",
    "Belt Bag",
    "Clutch & Evening",
    "Wristlet",
    "Wallet",
    "Accessory",
    "Other",
)

_RULES = (
    ("Wallet", r"continental clutch|wallet|card ?case|card holder|credit card|zip around|checkbook|coin purse|key ?(ring|chain|case)|passport"),
    ("Wristlet", r"wristlet"),
    ("Backpack", r"backpack|back pack"),
    ("Belt Bag", r"belt bag|sling|fanny|waist ?pack"),
    ("Travel", r"weekender|gym bag|duffle|duffel|carry ?all|travel|luggage|garment"),
    ("Crossbody", r"crossbody|cross body|camera bag|pouchette|messenger|saddle"),
    ("Satchel", r"satchel|doctor bag|barrel|bowler|speedy"),
    ("Tote", r"\btote\b|shopper|carryall|bucket"),
    ("Shoulder & Hobo", r"hobo|shoulder|baguette|drawstring|\bsac\b|bag\b.*shoulder"),
    ("Clutch & Evening", r"clutch|evening|pouch|framed purse|minaudi"),
    ("Accessory", r"replacement strap|strap for|\bstraps?$|bag strap|charm|scarf|umbrella|cosmetic|organizer|insert|gift card|\bhat\b|glove|phone case|airpod|key fob|tassel$|hangoff|hang-off"),
    # Dooney models whose names don't say the bag type.
    ("Crossbody", r"letter carrier|bailey bag|izzy bag"),
    ("Satchel", r"\bbarlow\b|\bjanine\b|\bpresley\b|\brussel\b|\bbrenna\b"),
    ("Tote", r"\blexington\b"),
)

# Not handbags or handbag accessories; the site leaves these out.
NOT_BAGS = r"\bshoes?\b|boat shoe|lace up|sneaker|\bboots?\b|loafer|sandal|\bwatch\b|catch ?all tray|\btray\b|candle|throw|pillow|apparel|t-shirt|\bshirt\b"


def is_bag(title):
    return not re.search(NOT_BAGS, title.lower())

_LICENSED = (
    ("NFL", r"\bnfl\b|chiefs|cowboys|packers|eagles|steelers|49ers|niners|bills|bears|patriots|giants.*nfl|ravens|broncos|raiders|seahawks|dolphins|bengals|browns|lions|vikings|saints|buccaneers|titans|colts|jaguars|texans|chargers|rams|cardinals.*nfl|falcons|panthers|commanders|jets"),
    ("MLB", r"\bmlb\b|yankees|dodgers|red sox|cubs|cardinals|astros|braves|phillies|mets|giants|orioles|angels|royals|tigers|pirates|reds|blue jays|marlins|nationals|rangers|mariners|padres|rockies|twins|guardians|white sox|brewers|diamondbacks|rays|athletics"),
    ("NBA", r"\bnba\b"),
    ("NHL", r"\bnhl\b"),
    ("Collegiate", r"collegiate|university|\bstate\b|college|crimson tide|buckeyes|bulldogs|longhorns|gators|tigers.*lsu"),
    ("Disney", r"disney|mickey|minnie"),
)


# Long enough to wear across the body.
CROSSBODY_DROP = 18.0


def _drop(pattern, text):
    m = re.search(pattern + r"[^.]*?(\d+(?:\.\d+)?)\s*(?:\"|in)", text)
    return float(m.group(1)) if m else None


def by_straps(description):
    """Bag type from the description's strap and handle drops, or "".

    Many bags are named only by model ("Alto Fernanda", "Belmar Janine 20"),
    but their descriptions give "Handle drop length 6". ... Strap drop
    length 21"." A top handle plus a long strap is a satchel, a long strap
    alone is a crossbody, and a shorter drop is carried on the shoulder.
    """
    text = (description or "").lower()
    handle = _drop(r"handle drop", text)
    strap = _drop(r"(?<!handle )(?:shoulder )?strap drop", text)
    if strap is not None and strap >= CROSSBODY_DROP:
        return "Satchel" if handle is not None and handle < 8 else "Crossbody"
    if strap is not None or (handle is not None and handle >= 8):
        return "Shoulder & Hobo"
    if handle is not None:
        return "Satchel"
    return ""


def classify(title, product_type="", tags=(), description=""):
    text = f"{title} {product_type}".lower().strip()
    for category, pattern in _RULES:
        if re.search(pattern, text):
            return category
    if any(t.strip().lower() == "slg" for t in tags):
        return "Wallet"  # small leather goods
    return by_straps(description) or "Other"


_LEATHER = r"leather|pebble|florentine|saffiano|calf|suede|croc|ostrich|patent|lambskin|nappa"
_FABRIC = r"canvas|nylon|cotton|coated|signature|jacquard|denim|fabric|straw|raffia|quilted|polyester|recycled"


def material_of(title, tags=(), description=""):
    """Leather, Fabric or "": store tags, then the title, then whichever
    material the description names first ("flat croc" -> Leather)."""
    lowered = {t.strip().lower() for t in tags}
    if "leather" in lowered:
        return "Leather"
    if "fabric" in lowered:
        return "Fabric"
    text = title.lower()
    if re.search(_LEATHER, text):
        return "Leather"
    if re.search(_FABRIC, text):
        return "Fabric"
    m = re.search(f"({_LEATHER})|({_FABRIC})", (description or "").lower())
    if m:
        return "Leather" if m.group(1) else "Fabric"
    return ""



def licensed_collection(title, tags=()):
    """The licensed line (NFL, MLB, college, Disney), or "" for regular bags."""
    text = f"{title} {' '.join(tags)}".lower()
    for name, pattern in _LICENSED:
        if re.search(pattern, text):
            return name
    return ""

"""The offer record every store produces."""

from dataclasses import asdict, dataclass, field


@dataclass
class Offer:
    store: str
    brand: str
    title: str
    url: str
    image: str
    category: str
    material: str
    collection: str  # licensed line such as "NFL", or "" for none
    price: float
    was: float
    colors: list = field(default_factory=list)
    in_stock: bool = True
    key: str = ""  # stable id across runs: "<domain>:<handle>"

    @property
    def pct_off(self):
        return int(round((self.was - self.price) / self.was * 100)) if self.was else 0

    @property
    def dollars_off(self):
        return round(self.was - self.price, 2)

    def to_dict(self):
        d = asdict(self)
        d["pct_off"] = self.pct_off
        return d

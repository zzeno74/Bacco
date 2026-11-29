from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Product:
    store: str
    url: str
    name: str
    price: float | None = None
    list_price: float | None = None  # prezzo barrato / "compare at"
    currency: str = "EUR"
    available: bool = True
    producer: str | None = None
    vintage: int | None = None
    format_ml: int | None = None
    wine_type: str | None = None  # rosso, bianco, rosato, bollicine, dolce, fortificato
    grapes: list[str] = field(default_factory=list)
    region: str | None = None
    country: str | None = None
    image: str | None = None
    gtin: str | None = None
    # Vivino (valorizzati da vivino.py, oppure direttamente dal negozio Vivino)
    vivino_rating: float | None = None
    vivino_count: int | None = None
    vivino_url: str | None = None
    # punteggi della critica riportati dal negozio: {"Wine Spectator": 94, "James Suckling": 95, ...}
    critics: dict = field(default_factory=dict)

    @property
    def discount_pct(self) -> float | None:
        if self.price and self.list_price and self.list_price > self.price:
            return round((1 - self.price / self.list_price) * 100, 1)
        return None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["discount_pct"] = self.discount_pct
        return d

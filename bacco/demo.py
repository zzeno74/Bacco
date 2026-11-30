"""Dati di esempio per provare il portale senza rete. Prezzi inventati."""
from .models import Product
from .normalize import enrich


def demo_products() -> list[Product]:
    raw = [
        ("tannico", "Barolo DOCG Bussia 2019 Prunotto 75cl", 58.0, 72.0, None),
        ("callmewine", "Prunotto Barolo Bussia 2019", 61.5, None, None),
        ("vivino", "Prunotto Barolo Bussia 2019", 55.9, 69.0, (4.4, 2100)),
        ("xtrawine", "Tignanello 2020 Antinori Toscana IGT", 129.0, 149.0, None),
        ("vivino", "Antinori Tignanello 2020", 135.0, None, (4.5, 35000)),
        ("vinocom", "Franciacorta Brut Cuvée Prestige Ca' del Bosco Magnum 1,5L", 79.9, 99.0, None),
        ("vivino", "Ca' del Bosco Franciacorta Cuvée Prestige Brut Magnum", 84.0, None, (4.1, 54000)),
        ("bernabei", "Etna Rosso 2021 Benanti Nerello Mascalese", 18.5, None, None),
        ("quadrifoglio", "Fiano di Avellino 2022 Ciro Picariello", 21.0, 26.0, None),
        ("vivino", "Ciro Picariello Fiano di Avellino 2022", 22.0, None, (4.3, 1800)),
        ("callmewine", "Champagne Brut Réserve Billecart-Salmon 75cl", 52.0, 63.0, None),
        ("vivino", "Billecart-Salmon Brut Réserve Champagne", 55.0, None, (4.3, 41000)),
    ]
    out = []
    for store, name, price, lp, viv in raw:
        p = Product(store=store, url=f"https://example.invalid/{store}/{abs(hash(name))}", name=name,
                    price=price, list_price=lp)
        if viv:
            p.vivino_rating, p.vivino_count = viv
        if "Tignanello" in name and store == "xtrawine":
            p.critics = {"Wine Spectator": 94, "James Suckling": 96}
        if "Barolo" in name and store == "tannico":
            p.critics = {"Wine Spectator": 92}
        out.append(enrich(p))
    return out

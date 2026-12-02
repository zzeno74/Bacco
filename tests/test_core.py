import json

from bacco.adapters.shopify import from_shopify
from bacco.extract import extract_product, parse_price
from bacco.matching import group_products
from bacco.models import Product
from bacco.normalize import enrich
from bacco.shipping import order_total
from bacco.site import decrypt_bytes, encrypt_bytes
from bacco.vivino import _from_match, _parse_search


def test_parse_price():
    assert parse_price("1.234,50 €") == 1234.5
    assert parse_price("€ 19,90") == 19.9
    assert parse_price("19.90") == 19.9


def test_jsonld_product():
    ld = {"@context": "https://schema.org", "@type": "Product", "name": "Brunello di Montalcino 2018 Biondi Santi 75 cl",
          "brand": {"@type": "Brand", "name": "Biondi Santi"},
          "offers": {"@type": "Offer", "price": "180.00", "priceCurrency": "EUR", "availability": "https://schema.org/InStock"}}
    html = f"<html><head><script type='application/ld+json'>{json.dumps(ld)}</script></head><body><del>220,00 €</del></body></html>"
    p = extract_product(html, "https://x/p", "test")
    assert p.price == 180 and p.list_price == 220 and p.discount_pct == 18.2
    assert p.wine_type == "rosso" and p.region == "Toscana" and p.grapes == ["Sangiovese"] and p.vintage == 2018


def test_shopify():
    sp = {"title": "Ferrari Perlé Trentodoc 2017 Magnum", "handle": "ferrari-perle", "vendor": "Ferrari", "product_type": "Spumante",
          "tags": ["Trentino"], "variants": [{"price": "79.00", "compare_at_price": "99.00", "available": True}], "images": []}
    p = from_shopify(sp, "s", "https://s")
    assert p.discount_pct == 20.2 and p.format_ml == 1500 and p.wine_type == "bollicine"
    assert from_shopify({**sp, "title": "Gift Card 50€", "product_type": "Gift card"}, "s", "https://s") is None


def test_shipping_tiers_and_free():
    rule = {"free_from": 69, "tiers": [{"max_bottles": 6, "fee": 6.8}, {"max_bottles": 12, "fee": 8.9}]}
    assert order_total(rule, 10, 6)["shipping"] == 6.8
    assert order_total(rule, 12, 6)["shipping"] == 0
    assert order_total({"fee": 7.9, "free_from": 99}, 20, 1)["bottles_for_free_shipping"] == 5


def test_matching():
    a = enrich(Product(store="a", url="1", name="Barolo Bussia 2019 Prunotto 75cl", price=50))
    b = enrich(Product(store="b", url="2", name="Prunotto Barolo Bussia 2019", price=52))
    c = enrich(Product(store="b", url="3", name="Prunotto Barbaresco 2019", price=40))
    d = enrich(Product(store="c", url="4", name="Prunotto Barolo Bussia 2018", price=48))
    groups = sorted(len(g) for g in group_products([a, b, c, d]))
    assert groups == [1, 1, 2]


def test_crypto_roundtrip():
    blob = encrypt_bytes(b"ciao", "pw")
    assert decrypt_bytes(blob, "pw") == b"ciao"


def test_vivino_match():
    m = {"vintage": {"year": 2019, "statistics": {"ratings_average": 4.4, "ratings_count": 900},
                     "wine": {"id": 1, "name": "Barolo Bussia", "type_id": 1, "winery": {"name": "Prunotto"},
                              "region": {"name": "Barolo", "country": {"name": "Italia"}}}},
         "price": {"amount": 55.0, "discounted_from": 69.0, "bottle_type": {"volume_ml": 750}}}
    p = _from_match(m, 1)
    assert p.vivino_rating == 4.4 and p.discount_pct == 20.3 and p.wine_type == "rosso"


def test_vivino_search_markup():
    html = """<div class='card card-lg'><div class='wine-card__winery'>Prunotto</div>
    <a href='/w/123' class='wine-card__name'>Barolo Bussia</a><div class='average__number'>4,4</div>
    <div class='average__stars'><div class='text-micro'>1.234 valutazioni</div></div></div>"""
    r = _parse_search(html)
    assert r[0]["rating"] == 4.4 and r[0]["count"] == 1234 and r[0]["url"].endswith("/w/123")


def test_critics():
    from bacco.normalize import detect_critics
    assert detect_critics("Wine Spectator 94/100 · JS: 95 · Tre Bicchieri") == {"Wine Spectator": 94, "James Suckling": 95, "Gambero Rosso": "3/3"}
    assert detect_critics("ws 94 we 90 WS 1990") == {}
    sp = {"title": "Sassicaia 2020", "handle": "s", "vendor": "Tenuta San Guido", "product_type": "Vino rosso",
          "tags": ["WS 97", "Toscana"], "variants": [{"price": "300"}], "images": []}
    assert from_shopify(sp, "s", "https://s").critics == {"Wine Spectator": 97}


def test_vivino_foreign_filtered():
    from bacco.vivino import is_italian_offer
    # marketplace Vivino (spesso venditori USA): prezzo non comprabile dall'Italia
    assert not is_italian_offer("http://www.vivino.com/wines/177155905")
    assert is_italian_offer("https://iselvatici.it/prodotto/chianti-vinsanto-2004/")
    assert not is_italian_offer("https://www.drinkdivino.com/x.html")
    m = {"vintage": {"year": 2019, "statistics": {}, "wine": {"id": 1, "name": "X", "type_id": 1}},
         "price": {"amount": 10, "url": "https://www.nolimitfinewines.com/p"}}
    assert _from_match(m, 1) is None


def test_shopify_skips_unavailable():
    sp = {"title": "Vino rosso X", "handle": "x", "product_type": "Vino", "tags": [],
          "variants": [{"price": "10", "available": False}], "images": []}
    assert from_shopify(sp, "s", "https://s") is None


def test_shopify_skips_not_available_eu():
    sp = {"title": "Ca' del Bosco Maurizio Zanella 1998", "handle": "z", "product_type": "Vino rosso",
          "tags": ["available_eu:boolean:false"], "variants": [{"price": "38.52", "available": True}], "images": []}
    assert from_shopify(sp, "s", "https://s") is None


def test_is_wine():
    from bacco.normalize import is_wine
    ok = lambda n: is_wine(Product(store="s", url="u", name=n))  # noqa: E731
    assert ok("Barolo 2019") and ok("Porto Tawny 10 anni") and ok("Sherry Fino")
    assert not ok("Grappa Stravecchia - San Leonardo") and not ok("Tonic Water Indian - Fever-Tree") and not ok("Tequila Añejo")


def test_sitemap_cdata():
    from bacco.adapters.sitemap import LOC
    assert LOC.findall("<loc><![CDATA[https://a.it/12-x.html]]></loc><loc> https://b.it/y </loc>") == ["https://a.it/12-x.html", "https://b.it/y"]


def test_critics_score_before_name():
    from bacco.normalize import detect_critics
    assert detect_critics("Premi: 90+ James Suckling, 90+ Rober Parker") == {"James Suckling": 90, "Robert Parker": 90}
    assert detect_critics("93 points from James Suckling; 95 Robert Parker points") == {"James Suckling": 93, "Robert Parker": 95}
    assert detect_critics("Giudizio di Tannico: 89/100 · nel 2019 James Suckling") == {}


def test_piedmont_classification():
    from bacco.normalize import detect_region_country, detect_type, reclassify
    from bacco.models import Product
    assert detect_region_country("Marchesi di Barolo Sarmassa Barolo DOCG 2015")[0] == "Piemonte"
    assert detect_region_country("Marchesi di Gresy Barbaresco Martinenga 2021")[0] == "Piemonte"
    assert detect_type("Pio Cesare Dolcetto d'Alba 2024") == "rosso"
    assert detect_type("Montalbera Ruche Monferrato La Tradizione 2024") == "rosso"
    assert detect_region_country("Montalbera Ruche Monferrato")[0] == "Piemonte"
    assert detect_type("Vin Santo del Chianti dolce") == "dolce"
    p = reclassify(Product(store="x", url="u", name="Marchesi Antinori Tignanello 2020", price=1.0, region="Marche", wine_type="dolce"))
    assert p.region is None


def test_structured_attributes_win_over_description():
    from bacco.normalize import enrich, is_wine
    from bacco.models import Product
    p = enrich(Product(store="t", url="u", name="Beneventano Falanghina IGT 2024 - Villa Raiano", price=1.0),
               "Regione: Campania | Vitigno: falanghina 100%", "come certi bianchi del Veneto")
    assert (p.region, p.wine_type) == ("Campania", "bianco")
    p = enrich(Product(store="q", url="u", name="Horst Sauer Muller Thurgau 2020 Germania", price=1.0),
               "Tipologia Bianco | Regione: Germania | Vitigni: 100% Muller Thurgau", "")
    assert p.country == "Germania" and p.region is None and p.grapes == ["Müller-Thurgau"]
    for n in ("Mistrà Pallini 1Litro", "Bussi Bag in Box Vino Rosso da 10 Litri", "Wine Box 5+1 Bourgogne Aligoté",
              "Campofiorin 2021 + Campofiorin 2022 - Masi", "Bottega Rosè Zero Alcol"):
        assert not is_wine(Product(store="x", url="u", name=n, price=1.0)), n
    assert is_wine(Product(store="x", url="u", name="Barolo DOCG 2019 Magnum", price=1.0))


def test_grouping_does_not_chain_same_store():
    from bacco.matching import group_products
    from bacco.models import Product
    ps = [Product(store="a", url="1", name="Pallini Mistra Anice", price=1.0),
          Product(store="b", url="2", name="Pallini Mistra Anice Secco", price=1.0),
          Product(store="a", url="3", name="Pallini Mistra Anice Secco Speciale", price=1.0)]
    for g in group_products(ps):
        assert len({p.store for p in g}) == len(g)


def test_white_and_red_mixed_names():
    from bacco.normalize import detect_type
    assert detect_type("Malvira Roero Arneis DOCG 2025") == "bianco"
    assert detect_type("Frescobaldi Mormoreto Toscana IGT Merlot Cabernet Franc Sauvignon") == "rosso"
    assert detect_type("Giuseppe Cortese Langhe Nebbiolo 2023") == "rosso"
    assert detect_type("Marchesi di Barolo Langhe Sauvignon Bianco 2025") == "bianco"
    assert detect_type("Whitehall Lane Cabernet Sauvignon 2018") == "rosso"


def test_shopify_tags_give_grapes():
    from bacco.normalize import enrich
    from bacco.models import Product
    p = enrich(Product(store="x", url="u", name="Cottanera L'Ardenza 2021", price=1.0),
               "Vino Rosso | Sicilia | Mondeuse | Syrah | 750ml | Un rosso dell'Etna")
    assert p.grapes == ["Syrah"] and p.region == "Sicilia"

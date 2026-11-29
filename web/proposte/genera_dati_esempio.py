import json, random
random.seed(7)
P = json.load(open("payload.json"))
stores = {k: s for k, s in P["stores"].items() if k not in ("amazon","winesearcher","esselunga","carrefour")}
for s in stores.values(): s["status"]="dati di esempio"
stores["esselunga"]=dict(P["stores"]["esselunga"],status="dati di esempio")
counts={"tannico":14820,"vinocom":9310,"bernabei":6120,"callmewine":11240,"xtrawine":17830,"quadrifoglio":2410,"vivino":3710,"esselunga":860}
for k,v in counts.items(): stores[k]["count"]=v
FMT={375:"Mezza (0,375 L)",750:"Bottiglia (0,75 L)",1500:"Magnum (1,5 L)"}
# name, producer, vintage, type, grapes, region, country, ml, base price, rating, count
W=[
("Barolo Bussia","Prunotto",2019,"rosso",["Nebbiolo"],"Piemonte","Italia",750,58,4.4,2100),
("Tignanello","Antinori",2020,"rosso",["Sangiovese","Cabernet Sauvignon"],"Toscana","Italia",750,129,4.5,35000),
("Franciacorta Cuvée Prestige Brut","Ca' del Bosco",None,"bollicine",["Chardonnay","Pinot Nero"],"Lombardia","Italia",1500,79.9,4.1,54000),
("Etna Rosso","Benanti",2021,"rosso",["Nerello Mascalese"],"Sicilia","Italia",750,18.5,3.9,4200),
("Fiano di Avellino","Ciro Picariello",2022,"bianco",["Fiano"],"Campania","Italia",750,21,4.3,1800),
("Champagne Brut Réserve","Billecart-Salmon",None,"bollicine",["Pinot Meunier","Chardonnay","Pinot Nero"],"Champagne","Francia",750,52,4.3,41000),
("Brunello di Montalcino","Il Poggione",2018,"rosso",["Sangiovese"],"Toscana","Italia",750,44,4.3,9800),
("Amarone della Valpolicella Classico","Tommasi",2018,"rosso",["Corvina","Rondinella"],"Veneto","Italia",750,46,4.2,12500),
("Verdicchio dei Castelli di Jesi Classico Superiore Podium","Garofoli",2020,"bianco",["Verdicchio"],"Marche","Italia",750,19.9,4.3,2600),
("Vintage Tunina","Jermann",2021,"bianco",["Sauvignon","Chardonnay"],"Friuli-Venezia Giulia","Italia",750,42,4.3,7400),
("Sassicaia","Tenuta San Guido",2020,"rosso",["Cabernet Sauvignon","Cabernet Franc"],"Toscana","Italia",750,265,4.6,28000),
("Chianti Classico Riserva","Fèlsina Rancia",2019,"rosso",["Sangiovese"],"Toscana","Italia",750,34,4.3,3900),
("Trento Brut Riserva Lunelli","Ferrari",2016,"bollicine",["Chardonnay"],"Trentino-Alto Adige","Italia",750,36,4.3,5100),
("Gewürztraminer Nussbaumer","Cantina Tramin",2022,"bianco",["Gewürztraminer"],"Trentino-Alto Adige","Italia",750,31,4.4,6200),
("Taurasi Radici","Mastroberardino",2017,"rosso",["Aglianico"],"Campania","Italia",750,29.5,4.1,3100),
("Primitivo di Manduria Es","Gianfranco Fino",2021,"rosso",["Primitivo"],"Puglia","Italia",750,49,4.4,8700),
("Cerasuolo d'Abruzzo","Valentini",2022,"rosato",["Montepulciano"],"Abruzzo","Italia",750,78,4.4,900),
("Chiaretto Bardolino","Le Fraghe",2023,"rosato",["Corvina","Rondinella"],"Veneto","Italia",750,13.5,3.8,700),
("Passito di Pantelleria Ben Ryé","Donnafugata",2021,"dolce",["Zibibbo"],"Sicilia","Italia",375,32,4.4,15000),
("Moscato d'Asti","Saracco",2023,"dolce",["Moscato Bianco"],"Piemonte","Italia",750,13,4.0,9900),
("Barbaresco","Produttori del Barbaresco",2019,"rosso",["Nebbiolo"],"Piemonte","Italia",750,38,4.3,11000),
("Lugana Molceo Riserva","Ottella",2021,"bianco",["Turbiana"],"Lombardia","Italia",750,22,4.1,2300),
("Rioja Gran Reserva 904","La Rioja Alta",2015,"rosso",["Tempranillo","Graciano"],"Rioja","Spagna",750,49,4.4,14000),
("Chablis Premier Cru Montée de Tonnerre","William Fèvre",2021,"bianco",["Chardonnay"],"Borgogna","Francia",750,48,4.2,3400),
("Riesling Kabinett Wehlener Sonnenuhr","Joh. Jos. Prüm",2021,"bianco",["Riesling"],"Mosella","Germania",750,39,4.3,5600),
("Porto Vintage","Taylor's",2017,"fortificato",["Touriga Nacional","Touriga Franca"],"Douro","Portogallo",750,85,4.5,4800),
("Marsala Superiore Riserva","Marco De Bartoli",None,"fortificato",["Grillo"],"Sicilia","Italia",500,36,4.2,650),
("Bolgheri Rosso","Le Macchiole",2022,"rosso",["Merlot","Cabernet Franc"],"Toscana","Italia",750,27,4.0,4600),
("Soave Classico Calvarino","Pieropan",2021,"bianco",["Garganega"],"Veneto","Italia",750,24,4.2,3700),
("Langhe Nebbiolo","G.D. Vajra",2022,"rosso",["Nebbiolo"],"Piemonte","Italia",750,22,4.0,5200),
("Champagne Grande Cuvée 172ème Édition","Krug",None,"bollicine",["Pinot Nero","Chardonnay","Pinot Meunier"],"Champagne","Francia",750,239,4.6,19000),
("Montepulciano d'Abruzzo","Emidio Pepe",2015,"rosso",["Montepulciano"],"Abruzzo","Italia",750,95,4.4,1600),
("Prosecco Superiore Valdobbiadene Cartizze","Bisol",None,"bollicine",["Glera"],"Veneto","Italia",750,24,4.1,2900),
("Rosé Whispering Angel","Château d'Esclans",2023,"rosato",["Grenache","Cinsault"],"Provenza","Francia",750,22,3.9,61000),
("Sagrantino di Montefalco 25 Anni","Arnaldo Caprai",2018,"rosso",["Sagrantino"],"Umbria","Italia",750,58,4.4,3300),
("Vermentino di Gallura Superiore Monteoro","Sella & Mosca",2022,"bianco",["Vermentino"],"Sardegna","Italia",750,16.5,3.9,2100),
]
keys=["tannico","vinocom","bernabei","callmewine","xtrawine","quadrifoglio","vivino"]
def ship(st, subtotal):
    s=stores[st]; fee=s["fee"] if s["fee"] is not None else 7.9
    if s["free_from"] is not None and subtotal>=s["free_from"]: return 0.0
    return fee
def calc(st,price,n):
    sub=round(price*n,2); sh=ship(st,sub); ff=stores[st]["free_from"]
    return {"bottles":n,"subtotal":sub,"shipping":sh,"total":round(sub+sh,2),"per_bottle":round((sub+sh)/n,2),
            "bottles_for_free_shipping": (max(1,-(-ff//price)) if ff else None) and int(max(1,-(-ff//price))),"shipping_verified":stores[st]["verified"]}
wines=[];offers=[]
for i,(nm,pr,vin,ty,gr,reg,co,ml,base,rat,cnt) in enumerate(W):
    k=random.choice([1,2,2,3,3,4])
    sts=random.sample(keys,k)
    sellers=[]
    for st in sts:
        price=round(base*random.uniform(0.9,1.12),1)
        lp=None;offer=None;disc=None
        r=random.random()
        if r<0.38:
            lp=round(price/random.uniform(0.7,0.88),0); disc=round((1-price/lp)*100,1)
            offer=f"-{round(disc)}%" if disc>=15 else None
            if r<0.08: offer="Codice BACCO10" ; 
        if ml==1500: pass
        sellers.append({"store":st,"store_name":stores[st]["name"],"url":"#","price":price,"list_price":lp,"discount_pct":disc,
            "available":random.random()>0.06,"offer":offer,"order":calc(st,price,6),"single":calc(st,price,1),
            "shipping_note":stores[st]["note"]})
    sellers.sort(key=lambda s:(not s["available"], s["order"]["per_bottle"]))
    vt=f" {vin}" if vin else ""
    fmt=FMT.get(ml, f"Bottiglia ({str(ml/1000).replace('.',',')} L)")
    w={"id":f"w{i}","name":f"{pr} {nm}{vt}","producer":pr,"vintage":vin,"type":ty,"grapes":gr,"region":reg,"country":co,
       "format_ml":ml,"format":fmt,"image":None,"rating":rat,"rating_count":cnt,"vivino_url":"#","sellers":sellers,
       "best":sellers[0]["store"],"min_price":min(s["price"] for s in sellers)}
    wines.append(w)
    for s in sellers:
        if s["offer"] and s["available"] and rat>=4.3: offers.append({"wine_id":w["id"],"store":s["store"],"url":"#","price":s["price"]})
out={"generated":"2026-11-29T04:12:00+00:00","settings":P["settings"],"stores":stores,"wines":wines,"offers":offers}
open("bacco-proposte/data.js","w").write("window.BACCO_DATA = "+json.dumps(out,ensure_ascii=False)+";\n")
print(len(wines),len({o['wine_id'] for o in offers}), min(w['min_price'] for w in wines), max(w['min_price'] for w in wines))

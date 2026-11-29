# Bacco

Portale personale che ogni notte legge i principali negozi di vino online, segnala le
offerte sulle bottiglie con punteggio Vivino di almeno 4,3 e permette di cercare e
confrontare i prezzi tra negozi, spedizione compresa.

## Come funziona

- **Ogni notte** (lunedì-sabato, 03:30) GitHub Actions legge le offerte e i prezzi:
  catalogo completo per i negozi su Shopify, Vivino tramite la sua ricerca interna,
  e ricontrollo delle bottiglie da 4,3+ già note per gli altri negozi.
- **Ogni domenica** legge il catalogo completo di tutti i negozi tramite le sitemap.
- Il punteggio Vivino di ogni bottiglia viene cercato una volta e messo in cache per 60 giorni.
- La stessa bottiglia su negozi diversi viene riconosciuta e confrontata con il costo
  reale per bottiglia, spedizione inclusa, per un ordine di 6 bottiglie (CAP 20135).
- È un'offerta un prezzo barrato con almeno il 15% di sconto, oppure un prezzo almeno
  del 15% sotto la mediana degli ultimi 60 giorni.
- Il portale è una pagina cifrata (AES-256): senza password non si legge nulla.
  Anche l'archivio con lo storico dei prezzi è salvato cifrato nel branch `state`.
- Le nuove offerte arrivano via email.

## Negozi

Configurati in [`config/stores.yaml`](config/stores.yaml), dove ci sono anche le regole di spedizione.
I costi di spedizione non verificati sono segnati come "stima" nel portale.

| Negozio | Metodo | Stato |
|---|---|---|
| Tannico, Vino.com, Bernabei, Carrefour | sitemap + dati strutturati della pagina | attivo |
| Callmewine, Xtrawine, Quadrifoglio Wine | Shopify `/products.json` (ripiego: sitemap) | attivo |
| Vivino | API interna non ufficiale | attivo |
| Esselunga | catalogo legato a login/CAP | disattivato, da valutare |
| Amazon | serve un account Amazon Associates | disattivato |
| Wine-Searcher | blocca i programmi automatici, API a pagamento | disattivato |

## Configurazione (una volta)

In **Settings → Secrets and variables → Actions** del repository:

- `BACCO_PASSWORD`: la password del portale.
- `SMTP_USER`: l'indirizzo Gmail che invia le email.
- `SMTP_PASSWORD`: una [password per le app](https://myaccount.google.com/apppasswords) di Google (non la password normale).
- `MAIL_TO`: l'indirizzo che riceve gli alert (se vuoto, uguale a `SMTP_USER`).

In **Settings → Pages**: "Source" = **GitHub Actions**.

Il portale è poi su `https://<utente>.github.io/<repository>/`.

## Uso locale

```bash
pip install -r requirements.txt
python -m bacco demo --out out          # portale con dati di esempio, password "demo"
BACCO_PASSWORD=... python -m bacco run --mode nightly --stores xtrawine --no-email
python -m pytest
```

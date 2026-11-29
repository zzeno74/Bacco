"""Email giornaliera con le nuove offerte (SMTP, es. Gmail con password per le app)."""
from __future__ import annotations

import html
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

log = logging.getLogger(__name__)


def _eur(v):
    return f"{v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def render(new_offers: list[dict], site_url: str | None, bottles: int) -> tuple[str, str]:
    subject = f"Bacco: {len(new_offers)} nuove offerte di vini da 4,3+ su Vivino"
    rows = []
    for o in new_offers:
        w, s = o["wine"], o["seller"]
        rows.append(
            f"<tr><td style='padding:8px;border-bottom:1px solid #eee'><b>{html.escape(w['name'])}</b><br>"
            f"<span style='color:#777;font-size:13px'>★ {w['rating']:.1f} · {html.escape(w.get('type') or '')} · "
            f"{html.escape(w.get('region') or w.get('country') or '')} · {html.escape(w['format'])}"
            + "".join(f" · {html.escape(k)} {html.escape(str(v))}" for k, v in (w.get("critics") or {}).items())
            + "</span></td>"
            f"<td style='padding:8px;border-bottom:1px solid #eee'>{html.escape(s['store_name'])}<br>"
            f"<span style='color:#2f6b3f;font-size:13px'>{html.escape(s['offer'])}</span></td>"
            f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:right'><b>{_eur(s['price'])}</b>"
            + (f"<br><s style='color:#999'>{_eur(s['list_price'])}</s>" if s.get("list_price") else "")
            + f"<br><span style='font-size:12px;color:#777'>{_eur(s['order']['per_bottle'])}/bt con spedizione ({bottles} bt)</span></td>"
            f"<td style='padding:8px;border-bottom:1px solid #eee'><a href='{html.escape(s['url'])}'>Apri</a></td></tr>"
        )
    link = f"<p><a href='{html.escape(site_url)}'>Apri il portale</a> per confrontare i negozi.</p>" if site_url else ""
    body = (
        "<div style='font-family:system-ui,sans-serif;max-width:760px'>"
        f"<h2 style='color:#7b1e3a'>Nuove offerte di oggi</h2>{link}"
        f"<table style='border-collapse:collapse;width:100%;font-size:14px'>{''.join(rows)}</table>"
        "<p style='color:#999;font-size:12px'>Le spese di spedizione segnate come stima vanno verificate sul sito del negozio.</p></div>"
    )
    return subject, body


def send(subject: str, body_html: str) -> bool:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER")
    pwd = os.environ.get("SMTP_PASSWORD")
    to = os.environ.get("MAIL_TO") or user
    if not (user and pwd and to):
        log.warning("Email non configurata (SMTP_USER/SMTP_PASSWORD/MAIL_TO): salto l'invio")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.attach(MIMEText(body_html, "html", "utf-8"))
    with smtplib.SMTP_SSL(host, port, timeout=60) as s:
        s.login(user, pwd)
        s.sendmail(user, [x.strip() for x in to.split(",")], msg.as_string())
    log.info("Email inviata a %s", to)
    return True

"""Apre il portale vero in un browser, filtra Rosso + Piemonte e stampa cosa vede l'utente."""
import os, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, capture_output=True)
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    for vp in ({"width": 1300, "height": 900}, {"width": 390, "height": 844}):
        b = p.chromium.launch(); pg = b.new_page(viewport=vp)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("https://zzeno74.github.io/Bacco/?nocache=1", wait_until="networkidle")
        pg.fill("#pw", os.environ["BACCO_PASSWORD"]); pg.click("#go")
        pg.wait_for_selector("[data-count]", state="attached", timeout=90000); pg.wait_for_timeout(3000)
        tab = pg.query_selector("[data-tab=search]")
        if tab: tab.click()
        print("viewport", vp, "errori JS", errs)
        print(" totale", pg.inner_text("[data-count]"))
        pg.click("button[data-type=rosso]"); pg.wait_for_timeout(500)
        print(" rosso", pg.inner_text("[data-count]"), "f-type=", pg.eval_on_selector("#f-type", "e=>e.value"))
        pg.select_option("#f-region", "Piemonte"); pg.wait_for_timeout(800)
        print(" rosso+Piemonte", pg.inner_text("[data-count]"), "card mostrate", pg.eval_on_selector_all("#results > *", "e=>e.length"))
        print(" stato filtri", pg.evaluate("""() => ({r: r_min.value, ws: document.querySelector('#ws-min').value, d: d_min.value,
            plo: p_lo.value, phi: p_hi.value, pmin: p_min_n.value, pmax: p_max_n.value, q: q.value,
            offer: f_offer.checked, multi: f_multi.checked, critic: f_critic.checked})""".replace("r_min", "document.querySelector('#r-min')")
            .replace("d_min", "document.querySelector('#d-min')").replace("p_lo", "document.querySelector('#p-lo')").replace("p_hi", "document.querySelector('#p-hi')")
            .replace("p_min_n", "document.querySelector('#p-min-n')").replace("p_max_n", "document.querySelector('#p-max-n')").replace("q.value", "document.querySelector('#q').value")
            .replace("f_offer", "document.querySelector('#f-offer')").replace("f_multi", "document.querySelector('#f-multi')").replace("f_critic", "document.querySelector('#f-critic')")))
        pg.click("#reset"); pg.wait_for_timeout(500)
        for q in ("rossi piemontesi", "rosso piemonte", "barolo"):
            pg.fill("#q", q); pg.wait_for_timeout(800); print(" cerca", repr(q), pg.inner_text("[data-count]"))
        pg.fill("#q", "")
        names = pg.eval_on_selector_all("#results h3", "e=>e.slice(0,15).map(x=>x.innerText)")
        print(" primi", names)
        b.close()

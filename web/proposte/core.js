/* Bacco: logica comune alle tre proposte (filtri, slider prezzo, ordinamento).
   Ogni proposta definisce solo l'aspetto: window.BaccoView = {card(w, highlight), storeRow(s)}. */
(function () {
  const DATA = window.BACCO_DATA;
  const TYPES = {rosso:"Rosso",bianco:"Bianco",rosato:"Rosato",bollicine:"Bollicine",dolce:"Dolce",fortificato:"Fortificato"};
  const $ = s => document.querySelector(s);
  const eur = v => v == null ? "–" : v.toLocaleString("it-IT",{style:"currency",currency:"EUR"});
  const eur0 = v => v.toLocaleString("it-IT",{style:"currency",currency:"EUR",maximumFractionDigits:0});
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const offerIds = new Set(DATA.offers.map(o => o.wine_id));

  /* Prezzo usato dai filtri: prezzo a bottiglia, oppure costo a bottiglia con spedizione su 6 bt. */
  const unitPrice = (w, withShip) => {
    const av = w.sellers.filter(s => s.available);
    const list = av.length ? av : w.sellers;
    return Math.min(...list.map(s => withShip ? s.order.per_bottle : s.price));
  };
  const maxDisc = w => Math.max(0, ...w.sellers.map(s => s.discount_pct || 0));

  /* Slider a doppia maniglia su scala non lineare: più precisione sui prezzi bassi,
     dove sta la maggior parte delle bottiglie. */
  function DualRange(root, lo, hi, onChange) {
    const a = root.querySelector("[data-lo]"), b = root.querySelector("[data-hi]");
    const na = root.querySelector("[data-nlo]"), nb = root.querySelector("[data-nhi]");
    const fill = root.querySelector("[data-fill]");
    const STEPS = 1000, k = 0.45;
    const toVal = t => { const v = lo + (hi - lo) * Math.pow(t / STEPS, 1 / k); return v < 30 ? Math.round(v) : v < 100 ? Math.round(v / 2) * 2 : Math.round(v / 5) * 5; };
    const toPos = v => Math.round(STEPS * Math.pow(Math.max(0, Math.min(1, (v - lo) / (hi - lo))), k));
    [a, b].forEach(el => { el.min = 0; el.max = STEPS; el.step = 1; });
    a.value = 0; b.value = STEPS;
    const state = {min: lo, max: hi};
    const paint = () => {
      const pa = a.value / STEPS * 100, pb = b.value / STEPS * 100;
      if (fill) { fill.style.left = pa + "%"; fill.style.right = (100 - pb) + "%"; }
      root.style.setProperty("--lo", pa + "%"); root.style.setProperty("--hi", pb + "%");
    };
    const fromSliders = (src) => {
      if (+a.value > +b.value - 10) { if (src === a) a.value = +b.value - 10; else b.value = +a.value + 10; }
      state.min = +a.value <= 0 ? lo : toVal(+a.value);
      state.max = +b.value >= STEPS ? hi : toVal(+b.value);
      if (na) na.value = Math.floor(state.min); if (nb) nb.value = Math.ceil(state.max);
      paint(); onChange(state);
    };
    a.addEventListener("input", () => fromSliders(a));
    b.addEventListener("input", () => fromSliders(b));
    const fromNumbers = () => {
      let mn = parseFloat(na.value), mx = parseFloat(nb.value);
      if (isNaN(mn)) mn = lo; if (isNaN(mx)) mx = hi;
      mn = Math.max(lo, Math.min(mn, hi)); mx = Math.max(mn, Math.min(mx, hi));
      state.min = mn; state.max = mx; a.value = toPos(mn); b.value = toPos(mx); paint(); onChange(state);
    };
    if (na) { na.min = lo; na.max = hi; na.value = Math.floor(lo); na.addEventListener("change", fromNumbers); }
    if (nb) { nb.min = lo; nb.max = hi; nb.value = Math.ceil(hi); nb.addEventListener("change", fromNumbers); }
    paint();
    return {
      state, toPos, STEPS,
      reset() { a.value = 0; b.value = STEPS; fromSliders(null); },
      setBounds(nlo, nhi) { lo = nlo; hi = nhi; this.reset(); if (na) { na.min = lo; na.max = hi; } if (nb) { nb.min = lo; nb.max = hi; } },
      get lo() { return lo; }, get hi() { return hi; }
    };
  }

  /* Istogramma dei prezzi sotto lo slider: le barre fuori dall'intervallo si spengono. */
  function histogram(el, values, range) {
    if (!el) return;
    const N = el.dataset.bins ? +el.dataset.bins : 28;
    const bins = new Array(N).fill(0);
    values.forEach(v => { const t = range.toPos(v) / range.STEPS; bins[Math.min(N - 1, Math.floor(t * N))]++; });
    const top = Math.max(1, ...bins);
    el.innerHTML = bins.map((c, i) => `<i style="height:${c ? 12 + 88 * c / top : 0}%" data-i="${i}"></i>`).join("");
    el._n = N;
  }
  function paintHistogram(el, range) {
    if (!el) return;
    const loT = range.toPos(range.state.min) / range.STEPS, hiT = range.toPos(range.state.max) / range.STEPS;
    el.querySelectorAll("i").forEach(b => { const c = (+b.dataset.i + 0.5) / el._n; b.classList.toggle("off", c < loT || c > hiT); });
  }

  function fillSelect(id, values, label) {
    const el = $(id); if (!el) return;
    [...new Set(values.filter(Boolean))].sort((x, y) => String(x).localeCompare(String(y), "it"))
      .forEach(v => { const o = document.createElement("option"); o.value = v; o.textContent = label ? label(v) : v; el.appendChild(o); });
  }

  function start() {
    const V = window.BaccoView, W = DATA.wines;
    const set = (sel, txt) => document.querySelectorAll(sel).forEach(e => e.textContent = txt);
    set("[data-updated]", new Date(DATA.generated).toLocaleString("it-IT", {dateStyle: "medium", timeStyle: "short"}));
    set("[data-nwines]", W.length.toLocaleString("it-IT"));
    set("[data-minr]", DATA.settings.min_rating.toString().replace(".", ","));
    set("[data-nb]", DATA.settings.bottles_per_order);
    set("[data-cap]", DATA.settings.cap);

    const offers = W.filter(w => offerIds.has(w.id)).sort((x, y) => (y.rating - x.rating) || (x.min_price - y.min_price));
    set("[data-noffers]", offers.length);
    const offersEl = $("#offers");
    const renderOffers = () => {
      const ship = $("#f-ship") && $("#f-ship").checked;
      const r = offerRange ? offerRange.state : null;
      const list = r ? offers.filter(w => { const p = unitPrice(w, ship); return p >= r.min && p <= r.max; }) : offers;
      set("[data-offers-count]", list.length);
      offersEl.innerHTML = list.length ? list.map(w => V.card(w, true)).join("") : V.empty("Nessuna offerta in questa fascia di prezzo.");
    };

    fillSelect("#f-grape", W.flatMap(w => w.grapes));
    fillSelect("#f-region", W.map(w => w.region));
    fillSelect("#f-country", W.map(w => w.country));
    const fm = {}; W.forEach(w => fm[w.format_ml] = w.format);
    Object.keys(fm).map(Number).sort((x, y) => x - y).forEach(ml => { const o = document.createElement("option"); o.value = ml; o.textContent = fm[ml]; $("#f-format").appendChild(o); });
    Object.entries(DATA.stores).forEach(([k, s]) => { const o = document.createElement("option"); o.value = k; o.textContent = s.name; $("#f-store").appendChild(o); });
    if ($("#stores")) $("#stores").innerHTML = Object.values(DATA.stores).map(V.storeRow).join("");

    /* chip delle tipologie (se la proposta le usa) */
    document.querySelectorAll("[data-type]").forEach(ch => ch.addEventListener("click", () => {
      const v = ch.dataset.type, inp = $("#f-type");
      inp.value = inp.value === v ? "" : v;
      document.querySelectorAll("[data-type]").forEach(c => c.classList.toggle("on", c.dataset.type === inp.value));
      search();
    }));

    const bounds = ship => { const ps = W.map(w => unitPrice(w, ship)); return [Math.floor(Math.min(...ps)), Math.ceil(Math.max(...ps))]; };
    let [lo, hi] = bounds(false);
    const priceRoot = $("#price"), hist = $("#p-hist");
    const range = DualRange(priceRoot, lo, hi, st => {
      set("[data-pmin]", eur0(st.min)); set("[data-pmax]", st.max >= range.hi ? eur0(st.max) + "+" : eur0(st.max));
      paintHistogram(hist, range); search();
    });
    histogram(hist, W.map(w => unitPrice(w, false)), range);

    /* slider prezzo anche nella sezione Offerte (se presente) */
    let offerRange = null;
    const oRoot = $("#oprice");
    if (oRoot) {
      const ob = (() => { const ps = offers.map(w => unitPrice(w, false)); return [Math.floor(Math.min(...ps)), Math.ceil(Math.max(...ps))]; })();
      offerRange = DualRange(oRoot, ob[0], ob[1], st => {
        set("[data-opmin]", eur0(st.min)); set("[data-opmax]", eur0(st.max)); renderOffers();
      });
      set("[data-opmin]", eur0(ob[0])); set("[data-opmax]", eur0(ob[1]));
    }

    const rating = $("#r-min"), disc = $("#d-min");
    const paintRange = el => { if (!el) return; const p = (el.value - el.min) / (el.max - el.min) * 100; el.style.setProperty("--p", p + "%"); };
    if (rating) rating.addEventListener("input", () => { set("[data-rmin]", +rating.value <= +rating.min ? "qualsiasi" : "★ " + (+rating.value).toFixed(1).replace(".", ",")); paintRange(rating); search(); });
    if (disc) disc.addEventListener("input", () => { set("[data-dmin]", +disc.value === 0 ? "qualsiasi" : "−" + disc.value + "%"); paintRange(disc); search(); });
    [rating, disc].forEach(paintRange);

    if ($("#f-ship")) $("#f-ship").addEventListener("change", () => {
      const ship = $("#f-ship").checked; [lo, hi] = bounds(ship);
      range.setBounds(lo, hi); histogram(hist, W.map(w => unitPrice(w, ship)), range); paintHistogram(hist, range);
      set("[data-pmin]", eur0(lo)); set("[data-pmax]", eur0(hi) + "+"); renderOffers(); search();
    });
    set("[data-pmin]", eur0(lo)); set("[data-pmax]", eur0(hi) + "+");

    document.querySelectorAll("#q,#f-grape,#f-region,#f-country,#f-format,#f-store,#f-sort,#f-offer,#f-multi")
      .forEach(el => el && el.addEventListener("input", search));
    const reset = $("#reset");
    if (reset) reset.addEventListener("click", () => {
      document.querySelectorAll("#q").forEach(e => e.value = "");
      ["#f-grape","#f-region","#f-country","#f-format","#f-store","#f-type"].forEach(s => $(s) && ($(s).value = ""));
      ["#f-offer","#f-multi"].forEach(s => $(s) && ($(s).checked = false));
      document.querySelectorAll("[data-type]").forEach(c => c.classList.toggle("on", c.dataset.type === ""));
      if (rating) { rating.value = rating.min; rating.dispatchEvent(new Event("input")); }
      if (disc) { disc.value = 0; disc.dispatchEvent(new Event("input")); }
      range.reset();
    });

    function search() {
      const q = ($("#q").value || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
      const f = id => ($(id) ? $(id).value : "");
      const minr = rating ? +rating.value : 0, mind = disc ? +disc.value : 0;
      const ship = $("#f-ship") && $("#f-ship").checked;
      const pr = range.state;
      let res = W.filter(w => {
        const p = unitPrice(w, ship);
        return (!f("#f-type") || w.type === f("#f-type")) && (!f("#f-grape") || w.grapes.includes(f("#f-grape"))) &&
          (!f("#f-region") || w.region === f("#f-region")) && (!f("#f-country") || w.country === f("#f-country")) &&
          (!f("#f-format") || w.format_ml == f("#f-format")) && (!f("#f-store") || w.sellers.some(s => s.store === f("#f-store"))) &&
          (!rating || minr <= +rating.min || (w.rating || 0) >= minr) && (!mind || maxDisc(w) >= mind) &&
          p >= pr.min && (pr.max >= range.hi || p <= pr.max) &&
          (!$("#f-offer") || !$("#f-offer").checked || w.sellers.some(s => s.offer)) &&
          (!$("#f-multi") || !$("#f-multi").checked || w.sellers.length > 1) &&
          (!q.length || q.every(t => `${w.name} ${w.producer || ""} ${w.region || ""} ${w.grapes.join(" ")}`.toLowerCase().includes(t)));
      });
      const sort = f("#f-sort");
      res.sort(sort === "price" ? (x, y) => unitPrice(x, ship) - unitPrice(y, ship) : sort === "price-desc" ? (x, y) => unitPrice(y, ship) - unitPrice(x, ship)
        : sort === "discount" ? (x, y) => maxDisc(y) - maxDisc(x) : sort === "multi" ? (x, y) => y.sellers.length - x.sellers.length
        : (x, y) => (y.rating || 0) - (x.rating || 0));
      set("[data-count]", res.length.toLocaleString("it-IT"));
      $("#results").innerHTML = res.slice(0, 200).map(w => V.card(w, false)).join("") || V.empty("Nessun vino con questi filtri. Prova ad allargare la fascia di prezzo.");
    }

    /* schede */
    const tabs = document.querySelectorAll("[data-tab]");
    tabs.forEach(b => b.addEventListener("click", () => {
      tabs.forEach(x => x.classList.toggle("on", x.dataset.tab === b.dataset.tab));
      ["offers", "search", "stores"].forEach(t => { const s = $("#tab-" + t); if (s) s.hidden = t !== b.dataset.tab; });
    }));

    renderOffers(); search();
  }

  /* Sagoma di bottiglia colorata per tipologia, usata quando il negozio non fornisce la foto. */
  function bottle(w) {
    if (w.image) return `<img class="bottle-img" loading="lazy" src="${esc(w.image)}" alt="">`;
    const sp = w.type === "bollicine", small = w.format_ml && w.format_ml < 750, big = w.format_ml >= 1500;
    const body = sp
      ? "M15 4h10v20c0 6 9 12 9 24v66a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V48c0-12 9-18 9-24z"
      : "M16 4h8v26c0 4 10 8 10 18v66a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V48c0-10 10-14 10-18z";
    return `<svg class="bottle t-${esc(w.type || "altro")}${small ? " small" : ""}${big ? " big" : ""}" viewBox="0 0 40 120" aria-hidden="true">
      <path class="glass" d="${body}"/><rect class="foil" x="${sp ? 14 : 15.5}" y="3" width="${sp ? 12 : 9}" height="${sp ? 16 : 11}" rx="1.5"/>
      <rect class="label" x="9" y="66" width="22" height="26" rx="1.5"/></svg>`;
  }

  /* Tabella di confronto prezzi (stessa struttura del portale attuale). */
  function sellerTable(w) {
    const nb = DATA.settings.bottles_per_order;
    const rows = w.sellers.map((s, i) => `<tr class="${i === 0 ? "best" : ""}${s.available ? "" : " na"}">
      <td><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.store_name)}</a>${s.available ? "" : ' <span class="est">non disponibile</span>'}${s.offer ? ` <span class="pill">${esc(s.offer)}</span>` : ""}</td>
      <td class="n">${eur(s.price)}${s.list_price ? `<s>${eur(s.list_price)}</s>` : ""}</td>
      <td class="n">${s.order.shipping ? eur(s.order.shipping) : "gratis"}${s.order.shipping_verified ? "" : ' <span class="est" title="' + esc(s.shipping_note || "stima") + '">stima</span>'}</td>
      <td class="n"><b>${eur(s.order.total)}</b><small>${eur(s.order.per_bottle)}/bt</small></td>
      <td class="n">${eur(s.single.total)}</td></tr>`).join("");
    return `<div class="tablewrap"><table class="cmp"><thead><tr><th>Negozio</th><th class="n">Prezzo</th><th class="n">Spedizione (${nb} bt)</th><th class="n">${nb} bottiglie</th><th class="n">1 bottiglia</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  }
  const tags = w => [w.grapes.slice(0, 2).join(", "), [w.region, w.country].filter(Boolean).join(", "), w.format_ml !== 750 ? w.format : ""].filter(Boolean);

  window.Bacco = {DATA, TYPES, eur, eur0, esc, offerIds, unitPrice, maxDisc, start, bottle, sellerTable, tags};
})();

"""HTTP client condiviso: user agent da browser, pausa tra le richieste, retry."""
from __future__ import annotations

import logging
import random
import time
from urllib.parse import urlparse

import requests

log = logging.getLogger(__name__)

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


# Ora limite (epoch) oltre la quale non si fanno più richieste: evita che GitHub interrompa
# il lavoro a metà senza salvare. La imposta __main__.run.
DEADLINE: float | None = None
DEADLINE_HIT = False


class Client:
    def __init__(self, delay: float = 1.5):
        self.s = requests.Session()
        self.s.headers.update(
            {
                "User-Agent": UA,
                "Accept-Language": "it-IT,it;q=0.9,en;q=0.6",
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
            }
        )
        self.delay = delay
        self._last: dict[str, float] = {}

    def _wait(self, url: str, delay: float | None):
        host = urlparse(url).netloc
        d = self.delay if delay is None else delay
        elapsed = time.time() - self._last.get(host, 0)
        if elapsed < d:
            time.sleep(d - elapsed + random.uniform(0, 0.4))
        self._last[host] = time.time()

    def get(self, url: str, *, delay: float | None = None, retries: int = 2, **kw):
        """Ritorna la Response oppure None (errori/blocchi vengono loggati, non sollevati)."""
        for attempt in range(retries + 1):
            if DEADLINE and time.time() > DEADLINE:
                global DEADLINE_HIT
                DEADLINE_HIT = True
                return None
            self._wait(url, delay)
            try:
                r = self.s.get(url, timeout=30, **kw)
            except requests.RequestException as e:
                log.warning("GET %s errore %s", url, e)
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code == 200:
                return r
            if r.status_code in (429, 503):
                log.warning("GET %s -> %s, attendo", url, r.status_code)
                time.sleep(15 * (attempt + 1))
                continue
            log.info("GET %s -> %s", url, r.status_code)
            return None
        return None

    def json(self, url: str, **kw):
        r = self.get(url, **kw)
        if r is None:
            return None
        try:
            return r.json()
        except ValueError:
            return None

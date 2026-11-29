"""Genera il portale: una pagina HTML unica con i dati compressi e cifrati (AES-GCM).

La pagina si apre solo con la password (secret BACCO_PASSWORD): chi visita il sito
senza password vede solo il riquadro di accesso.
"""
from __future__ import annotations

import base64
import gzip
import json
import os
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERATIONS = 310_000
TEMPLATE = Path(__file__).resolve().parent.parent / "web" / "template.html"
ICONS = TEMPLATE.parent / "icons"  # favicon, icona per Dock/Home e manifest, copiati accanto alla pagina


def _key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    return kdf.derive(password.encode())


def encrypt_bytes(data: bytes, password: str) -> dict:
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_key(password, salt)).encrypt(iv, data, None)
    b = lambda x: base64.b64encode(x).decode()  # noqa: E731
    return {"salt": b(salt), "iv": b(iv), "ct": b(ct), "iter": ITERATIONS}


def decrypt_bytes(blob: dict, password: str) -> bytes:
    d = lambda k: base64.b64decode(blob[k])  # noqa: E731
    return AESGCM(_key(password, d("salt"))).decrypt(d("iv"), d("ct"), None)


def build_site(payload: dict, password: str, out_dir: str | Path) -> Path:
    raw = gzip.compress(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(), 9)
    blob = encrypt_bytes(raw, password)
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__BLOB__*/null", json.dumps(blob))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    for f in ICONS.glob("*"):
        (out / f.name).write_bytes(f.read_bytes())
    (out / ".nojekyll").write_text("")
    (out / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    return out / "index.html"

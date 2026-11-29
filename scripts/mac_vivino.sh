#!/bin/bash
# Cerca i punteggi Vivino dal computer di casa (Vivino blocca i server di GitHub).
# Uso: BACCO_PASSWORD=... scripts/mac_vivino.sh   (la password può stare nel Portachiavi, vedi sotto)
set -euo pipefail
cd "$(dirname "$0")/.."
LOG="$HOME/Library/Logs/bacco-vivino.log"
exec >>"$LOG" 2>&1
echo "=== $(date) ==="

if [ -z "${BACCO_PASSWORD:-}" ]; then
  BACCO_PASSWORD=$(security find-generic-password -s bacco -a portale -w 2>/dev/null || true)
fi
[ -n "$BACCO_PASSWORD" ] || { echo "manca la password (Portachiavi: servizio 'bacco', account 'portale')"; exit 1; }
export BACCO_PASSWORD

git fetch -q origin main state
git checkout -q main && git reset -q --hard origin/main
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip -q install -r requirements.txt

mkdir -p state data ratings
git show origin/state:bacco.db.enc > state/bacco.db.enc
.venv/bin/python -m bacco unpack --db data/bacco.db --enc state/bacco.db.enc
if git fetch -q origin ratings 2>/dev/null; then git show FETCH_HEAD:vivino.enc > ratings/vivino.enc || true; fi

.venv/bin/python -m bacco ratings --db data/bacco.db --ratings ratings/vivino.enc \
  --vivino-budget "${BUDGET:-500}" --rating-minutes "${MINUTES:-60}"

# pubblica il file cifrato sul branch "ratings"
TMP=$(mktemp -d)
cp ratings/vivino.enc "$TMP/vivino.enc"
cd "$TMP"
git init -q -b ratings
git -c user.name="bacco-mac" -c user.email="bacco-mac@users.noreply.github.com" add vivino.enc
git -c user.name="bacco-mac" -c user.email="bacco-mac@users.noreply.github.com" commit -qm "Punteggi Vivino $(date +%F)"
git push -q -f "$(cd - >/dev/null; git remote get-url origin)" ratings
echo "fatto"

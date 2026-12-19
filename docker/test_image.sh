#!/usr/bin/env bash
# Vérifie l'image Docker comme un hébergeur la verrait : build, run, HTTP.
# Usage : docker/test_image.sh            (dépôt réel + contexte incomplet)
#         docker/test_image.sh complet    (dépôt réel, page d'attente interdite)
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:-souple}"
TMP="$(mktemp -d)"
CONTENEURS=()
nettoyer() {
  for c in "${CONTENEURS[@]:-}"; do [ -z "$c" ] || docker rm -f "$c" >/dev/null 2>&1 || true; done
  rm -rf "$TMP"
}
trap nettoyer EXIT

echec() { echo "ÉCHEC : $*" >&2; exit 1; }
ok() { echo "ok : $*"; }

# lancer <image> : démarre sur un PORT imposé (comme Render) et place l'adresse dans BASE
lancer() {
  CID="$(docker run -d -e PORT=10000 -p 127.0.0.1::10000 "$1")"
  CONTENEURS+=("$CID")
  BASE="http://$(docker port "$CID" 10000/tcp | head -1)"
  for _ in $(seq 1 40); do
    curl -fs "$BASE/api/sante" >"$TMP/sante.json" 2>/dev/null && return 0
    [ "$(docker inspect -f '{{.State.Running}}' "$CID")" = true ] || break
    sleep 0.5
  done
  docker logs "$CID" >&2
  echec "/api/sante ne répond pas"
}

echo "== contexte incomplet (ni backend, ni base, ni frontend) =="
mkdir "$TMP/vide"
cp -R Dockerfile .dockerignore docker "$TMP/vide/"
docker build -q -t relais:vide "$TMP/vide" >/dev/null
lancer relais:vide
grep -q '"attente"' "$TMP/sante.json" || echec "la page d'attente doit se déclarer dans /api/sante"
curl -fs "$BASE/" | grep -q "Relais" || echec "/ n'affiche pas la page d'attente"
[ "$(curl -s -o /dev/null -w '%{http_code}' "$BASE/api/dossiers")" = 503 ] || echec "une route absente doit répondre 503"
ok "page d'attente"

echo "== dépôt réel =="
docker build -q -t relais . >/dev/null
lancer relais
cat "$TMP/sante.json"; echo
curl -fs "$BASE/" | grep -qi "<!doctype html" || echec "/ ne renvoie pas de HTML"
ok "/api/sante et /"

docker exec "$CID" sh -c '[ "$(id -u)" != 0 ]' || echec "le conteneur tourne en root"
docker exec "$CID" sh -c '[ ! -e /app/data ] && [ -z "$(find /app -name ".env*" -not -path "*/.venv/*")" ]' \
  || echec "exports bruts ou fichier .env dans l'image"
ok "ni root, ni exports bruts, ni .env"

if grep -q '"attente"' "$TMP/sante.json"; then
  [ "$MODE" != complet ] || echec "page d'attente alors que l'application complète est demandée"
  echo "PARTIEL : l'application n'est pas complète, la page d'attente répond."
  exit 0
fi

docker exec "$CID" sh -c '[ "$RELAIS_DB" != /app/db/relais.sqlite ] && [ -w "$RELAIS_DB" ] && [ ! -w /app/db/relais.sqlite ]' \
  || echec "la base de départ doit rester intacte, la copie de travail modifiable"
ok "copie de travail de la base"
curl -fs "$BASE/d/LY25-0646" | grep -qi "<!doctype html" || echec "lien direct /d/:id cassé"
curl -fs "$BASE/api/dossiers/LY25-0646" | grep -q "LY25-0646" || echec "dossier LY25-0646 introuvable"
ok "lien direct et dossier LY25-0646"
echo "COMPLET : l'image sert l'application."

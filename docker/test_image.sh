#!/usr/bin/env bash
# Vérifie l'image Docker comme un hébergeur la verrait : build, run, HTTP.
# Usage : docker/test_image.sh            (dépôt réel + contexte incomplet)
#         docker/test_image.sh complet    (dépôt réel, page d'attente interdite)
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:-souple}"
TMP="$(mktemp -d)"
CONTENEURS=()
VOLUME=""
nettoyer() {
  for c in "${CONTENEURS[@]:-}"; do [ -z "$c" ] || docker rm -f "$c" >/dev/null 2>&1 || true; done
  [ -z "$VOLUME" ] || docker volume rm "$VOLUME" >/dev/null 2>&1 || true
  rm -rf "$TMP"
}
trap nettoyer EXIT

echec() { echo "ÉCHEC : $*" >&2; exit 1; }
ok() { echo "ok : $*"; }

# lancer <image> [options docker] : démarre sur un PORT imposé (comme Render) et place l'adresse dans BASE
lancer() {
  local image="$1"; shift
  CID="$(docker run -d -e PORT=10000 -e RELAIS_ECRITURES_PAR_MINUTE=600 -p 127.0.0.1::10000 "$@" "$image")"
  CONTENEURS+=("$CID")
  attendre
}

# attendre : l'adresse change à chaque démarrage, car Docker choisit le port libre
attendre() {
  BASE="http://$(docker port "$CID" 10000/tcp | head -1)"
  for _ in $(seq 1 40); do
    curl -fs "$BASE/api/sante" >"$TMP/sante.json" 2>/dev/null && return 0
    [ "$(docker inspect -f '{{.State.Running}}' "$CID")" = true ] || break
    sleep 0.5
  done
  docker logs "$CID" >&2
  echec "/api/sante ne répond pas"
}

envoyer() { curl -fsS -H 'Content-Type: application/json' -d "$2" "$BASE/api/$1"; }

valider_une_facture() {
  local ticket
  ticket="$(envoyer dictee '{"intervention_id":"LY25-0646","texte":"Un compresseur hermétique remplacé, référence COMP-KAL-100, une heure sur place, ça marche."}')"
  envoyer dossiers/LY25-0646/ticket "{\"ticket\":$ticket,\"auteur\":\"Technicien\"}" >/dev/null
  # L'empreinte désigne la facture relue ; une image antérieure à ce contrôle n'en donne pas.
  local empreinte
  empreinte="$(curl -fsS "$BASE/api/dossiers/LY25-0646/facture" | sed -n 's/.*"empreinte":"\([^"]*\)".*/\1/p')"
  envoyer dossiers/LY25-0646/facture/valider "{\"auteur\":\"Comptabilité\"${empreinte:+,\"empreinte\":\"$empreinte\"}}" >/dev/null
  facture_validee || echec "la facture n'a pas été validée"
}

facture_validee() { curl -fs "$BASE/api/dossiers/LY25-0646" | grep -q '"validee_par":"Comptabilité"'; }

# Comme après un redéploiement : la base de départ de l'image est plus récente que la copie de travail.
redemarrer_avec_une_base_plus_recente() {
  sleep 1
  docker exec -u root "$CID" touch /app/db/relais.sqlite
  docker restart "$CID" >/dev/null
  attendre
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

echo "== redémarrages =="
VOLUME="$(docker volume create)"
lancer relais -v "$VOLUME:/travail"
valider_une_facture
redemarrer_avec_une_base_plus_recente
facture_validee || echec "sans RELAIS_DEMO, la facture validée est perdue au redémarrage"
docker rm -f "$CID" >/dev/null
lancer relais -v "$VOLUME:/travail"
facture_validee || echec "sans RELAIS_DEMO, la facture validée est perdue dans un nouveau conteneur"
ok "sans RELAIS_DEMO, les saisies survivent au redémarrage et au remplacement du conteneur"

lancer relais -e RELAIS_DEMO=1
valider_une_facture
redemarrer_avec_une_base_plus_recente
! facture_validee || echec "avec RELAIS_DEMO=1, la démo doit repartir de zéro"
ok "avec RELAIS_DEMO=1, la démo repart de zéro"

RELAIS_RESET_JETON="${RELAIS_RESET_JETON:-jeton-jetable-$$}"
export RELAIS_RESET_JETON
lancer relais -e RELAIS_DEMO=1 -e RELAIS_RESET_JETON
valider_une_facture
refus="$(curl -s -o /dev/null -w '%{http_code}' -X POST "$BASE/api/demo/reset")"
[ "$refus" = 403 ] && facture_validee || echec "sans le jeton, la remise à zéro doit être refusée (reçu $refus)"
curl -fsS -X POST -H "X-Relais-Reset: $RELAIS_RESET_JETON" "$BASE/api/demo/reset" >/dev/null
! facture_validee || echec "avec le jeton, la démo doit repartir de zéro"
ok "la remise à zéro exige le jeton quand RELAIS_RESET_JETON est défini"
echo "COMPLET : l'image sert l'application."

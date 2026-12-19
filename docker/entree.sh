#!/bin/sh
# Démarrage du conteneur : copie de travail de la base, puis l'API qui sert aussi les écrans.
set -eu
cd /app
PORT="${PORT:-8765}"

manque=""
[ -f backend/relais/api.py ] || manque="$manque API"
[ -f db/relais.sqlite ] || manque="$manque base"
[ -f frontend/dist/index.html ] || manque="$manque écrans"
if [ -n "$manque" ]; then
  echo "Relais incomplet, page d'attente. Manque :$manque"
  exec python docker/attente.py "$PORT" "$manque"
fi

cp db/relais.sqlite "$RELAIS_DB"
# Un seul processus : SQLite n'a qu'un écrivain et la base de travail est locale au conteneur.
exec uvicorn relais.api:app --app-dir backend --host 0.0.0.0 --port "$PORT"

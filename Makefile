.PHONY: dev test build db image

# API sur 8765, écrans sur 5183 (Vite relaie /api vers l'API). Ctrl-C arrête les deux.
dev:
	@trap 'kill 0' INT TERM EXIT; \
	uv run --project backend uvicorn relais.api:app --app-dir backend --port 8765 --reload & \
	(cd frontend && npm install && npm run dev) & \
	wait

test:
	uv run --project backend pytest backend/tests

build:
	docker build -t relais .

# Reconstruit db/relais.sqlite à partir des exports de data/
db:
	uv run db/build_db.py

# Construit puis vérifie l'image comme un hébergeur
image:
	docker/test_image.sh

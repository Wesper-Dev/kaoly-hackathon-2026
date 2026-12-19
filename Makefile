.PHONY: dev test build db image

# API sur 8765, écrans sur 5183 (Vite relaie /api vers l'API). Ctrl-C arrête les deux.
# Ports occupés : make dev API=8766 ECRANS=5184
API ?= 8765
ECRANS ?= 5183
dev:
	@trap 'kill 0' INT TERM EXIT; \
	RELAIS_DEMO=1 uv run --project backend uvicorn relais.api:app --app-dir backend --port $(API) --reload & \
	(cd frontend && npm install && RELAIS_API=http://127.0.0.1:$(API) PORT_ECRANS=$(ECRANS) npm run dev) & \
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

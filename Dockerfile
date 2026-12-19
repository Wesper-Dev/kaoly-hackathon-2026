# Image unique : écrans + API + base de départ. Construite à l'identique en local, sur Render ou sur un VPS.
# Un lot absent (backend, base ou écrans) n'empêche pas la construction : docker/entree.sh sert une page d'attente.

FROM node:24-slim AS ecrans
WORKDIR /src
# docker/ existe toujours : il évite que COPY échoue quand frontend/ est absent.
COPY docker/attente.py fronten[d]/package*.json ./frontend/
RUN cd frontend && if [ -f package.json ]; then npm ci --no-audit --no-fund; fi
COPY . .
RUN mkdir -p frontend/dist && cd frontend && if [ -f package.json ] && [ -f index.html ]; then npm run build; fi

FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 \
    PATH=/app/backend/.venv/bin:$PATH RELAIS_DB=/travail/relais.sqlite
COPY . .
RUN if [ -f backend/pyproject.toml ]; then uv sync --project backend --no-dev; fi
COPY --from=ecrans /src/frontend/dist ./frontend/dist
RUN useradd --system relais && mkdir /travail && chown relais /travail
USER relais
EXPOSE 8765
CMD ["sh", "docker/entree.sh"]

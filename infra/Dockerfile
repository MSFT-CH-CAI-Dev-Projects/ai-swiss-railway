FROM node:24-bookworm-slim AS frontend
WORKDIR /build/src/frontends/hub
COPY src/frontends/hub/package.json src/frontends/hub/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY src/frontends/hub/index.html src/frontends/hub/tsconfig.json src/frontends/hub/vite.config.ts ./
COPY src/frontends/hub/src ./src
COPY docs/assets/readme-hero.jpg /build/docs/assets/readme-hero.jpg
RUN npm run build

FROM python:3.12-slim-bookworm AS backend
COPY --from=ghcr.io/astral-sh/uv:0.12.22 /uv /usr/local/bin/uv
WORKDIR /app
COPY src/backends/hub-api/pyproject.toml src/backends/hub-api/uv.lock ./
COPY src/backends/hub-api/src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY --from=backend /app/.venv ./.venv
COPY --from=frontend /build/src/frontends/hub/dist ./static
COPY data/synthetic/uc-001/runtime ./fixtures/uc-001
COPY data/synthetic/uc-002/runtime ./fixtures/uc-002
COPY data/synthetic/shared/events-0117.json ./fixtures/shared/events-0117.json
USER 10001:10001
EXPOSE 8000
CMD ["/app/.venv/bin/uvicorn", "hub_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
